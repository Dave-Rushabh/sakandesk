"""Brings in buildings, homes and leases from an Excel, CSV or JSON file.

Two rules:
1. Check everything first and save all of it or none of it, so a file is never half imported.
2. The file is data. It is never run, and formulas in Excel are read as their last result.
"""

import csv
import io
import json
import zipfile
from datetime import date, datetime
from typing import Annotated

from openpyxl import load_workbook
from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Building, Language, Lease, Tenant, Unit
from app.schemas import ImportProblem, ImportReport

MAX_BYTES = 4 * 1024 * 1024
MAX_UNPACKED_BYTES = 80 * 1024 * 1024
MAX_ROWS = 20_000
MAX_PROBLEMS_SHOWN = 50


# Pydantic's own messages are written for programmers. These are for the person with the file.
DATE_HELP = "Write dates as 2026-01-31 or 31/01/2026"
PLAIN_WORDS = {
    "missing": "Fill in this column",
    "string_type": "Fill in this column",
    "int_type": "Fill in this column",
    "int_parsing": "Write a whole number",
    "int_from_float": "Write a whole number",
    "enum": "Write en or ar",
    "date_type": DATE_HELP,
    "date_parsing": DATE_HELP,
    "date_from_datetime_parsing": DATE_HELP,
    "date_from_datetime_inexact": DATE_HELP,
    "greater_than_equal": "This number is too small",
    "less_than_equal": "This number is too large",
    "string_too_long": "This text is too long",
}


class ImportFileError(Exception):
    """The file as a whole can't be read."""


def read_date(value):
    """Accept a real Excel date, 2026-01-31 or 31/01/2026."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, str) and "/" in value:
        try:
            return datetime.strptime(value.strip(), "%d/%m/%Y").date()
        except ValueError:
            raise ValueError(DATE_HELP) from None
    return value


def read_text(value):
    """Excel stores 504 as the number 504.0."""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value) if isinstance(value, int) else value


Text = Annotated[str, BeforeValidator(read_text), Field(min_length=1, max_length=120)]
Day = Annotated[date, BeforeValidator(read_date)]


class ImportRow(BaseModel):
    """One home. Leave every tenant column empty for a home that nobody rents."""

    model_config = ConfigDict(str_strip_whitespace=True)

    building_en: Text
    building_ar: Text
    floor: int = Field(ge=-5, le=200)
    unit: Annotated[str, BeforeValidator(read_text), Field(min_length=1, max_length=20)]
    tenant_name: Text | None = None
    language: Language | None = None
    lease_start: Day | None = None
    lease_end: Day | None = None
    tenant_pays_below_aed: int | None = Field(default=None, ge=0, le=100_000)

    @model_validator(mode="after")
    def tenant_is_complete(self):
        tenant = [self.tenant_name, self.language, self.lease_start, self.lease_end,
                  self.tenant_pays_below_aed]  # fmt: skip
        if any(x is not None for x in tenant):
            if any(x is None for x in tenant):
                raise ValueError("Fill in all tenant columns, or leave all of them empty")
            if self.lease_end < self.lease_start:
                raise ValueError("The lease ends before it starts")
        return self


COLUMNS = list(ImportRow.model_fields)


def read_rows(filename: str, content: bytes) -> list[tuple[int, dict]]:
    """Return (row number as the person sees it, the row) for each row that isn't empty."""
    kind = filename.lower().rpartition(".")[2]
    try:
        if kind == "json":
            data = json.loads(content.decode("utf-8-sig"))
            if not isinstance(data, list) or not all(isinstance(x, dict) for x in data):
                raise ImportFileError("The JSON file must be a list of objects")
            rows = list(enumerate(data, start=1))
        elif kind == "csv":
            reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
            rows = list(enumerate(reader, start=2))  # Row 1 holds the column names.
        elif kind == "xlsx":
            rows = read_excel(content)
        else:
            raise ImportFileError("Use an Excel (.xlsx), CSV or JSON file")
    except ImportFileError:
        raise
    except Exception as error:  # Broken files fail in many ways. All mean the same to a person.
        raise ImportFileError("This file is damaged or isn't saved as UTF-8 text") from error

    cleaned = []
    for number, row in rows:
        values = {
            str(key).strip().lower(): None if isinstance(x, str) and not x.strip() else x
            for key, x in row.items()
            if key is not None
        }
        if any(x is not None for x in values.values()):
            cleaned.append((number, values))
    if not cleaned:
        raise ImportFileError("The file has no rows")
    if len(cleaned) > MAX_ROWS:
        raise ImportFileError(f"Import at most {MAX_ROWS:,} rows at a time")
    missing = [x for x in ("building_en", "building_ar", "floor", "unit") if x not in cleaned[0][1]]
    if missing:
        raise ImportFileError(f"Missing columns: {', '.join(missing)}")
    return cleaned


def read_excel(content: bytes) -> list[tuple[int, dict]]:
    # An .xlsx is a zip. A tiny one can unpack to gigabytes, so check the size first.
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        if sum(x.file_size for x in archive.infolist()) > MAX_UNPACKED_BYTES:
            raise ImportFileError("This Excel file is too large")
    # openpyxl uses defusedxml when it is installed, which blocks XML attacks.
    book = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    lines = book.worksheets[0].iter_rows(values_only=True, max_row=MAX_ROWS + 2, max_col=50)
    header = next(lines, ())
    return [(n, dict(zip(header, line, strict=False))) for n, line in enumerate(lines, start=2)]


def import_file(session: Session, filename: str, content: bytes) -> ImportReport:
    """Put the rows into the session. The caller decides whether to commit or roll back."""
    if len(content) > MAX_BYTES:
        raise ImportFileError("The file is larger than 4 MB")
    rows = read_rows(filename, content)
    report = ImportReport(saved=False, rows=len(rows))

    def problem(row: int, column: str | None, text: str) -> None:
        report.problem_count += 1
        if len(report.problems) < MAX_PROBLEMS_SHOWN:
            report.problems.append(ImportProblem(row=row, column=column, problem=text))

    # Load what exists once, then look things up in dictionaries, not one query per row.
    buildings = {x.name_en.lower(): x for x in session.scalars(select(Building))}
    units = {(x.building_id, x.number): x for x in session.scalars(select(Unit))}
    leases: dict[int, list[Lease]] = {}
    for lease in session.scalars(select(Lease)):
        leases.setdefault(id(session.get(Unit, lease.unit_id)), []).append(lease)  # by home
    tenants = {x.id: x for x in session.scalars(select(Tenant))}
    new_units: dict[tuple[int, str], Unit] = {}
    seen: set[tuple[str, str, date | None]] = set()

    for number, values in rows:
        try:
            row = ImportRow.model_validate(values)
        except ValidationError as error:
            for item in error.errors():
                column = str(item["loc"][0]) if item["loc"] else None
                words = PLAIN_WORDS.get(item["type"], item["msg"].removeprefix("Value error, "))
                problem(number, column, words)
            continue

        key = (row.building_en.lower(), row.unit, row.lease_start)
        if key in seen:
            problem(number, "unit", "This home is in the file twice")
            continue
        seen.add(key)

        building = buildings.get(row.building_en.lower())
        if building is None:
            building = Building(name_en=row.building_en, name_ar=row.building_ar)
            session.add(building)
            buildings[row.building_en.lower()] = building
            report.new_buildings += 1
        unit = units.get((building.id, row.unit)) or new_units.get((id(building), row.unit))
        if unit is None:
            unit = Unit(building=building, floor=row.floor, number=row.unit)
            session.add(unit)
            new_units[id(building), row.unit] = unit
            report.new_homes += 1
        if row.tenant_name is None:
            continue

        home_leases = leases.setdefault(id(unit), [])
        same = next(
            (
                x
                for x in home_leases
                if x.start_date == row.lease_start
                and (x.tenant or tenants[x.tenant_id]).name == row.tenant_name
            ),
            None,
        )
        if any(
            x is not same and x.start_date <= row.lease_end and row.lease_start <= x.end_date
            for x in home_leases
        ):
            problem(number, "lease_start", "This home already has another lease in these dates")
            continue
        if same is None:
            tenant = Tenant(name=row.tenant_name, preferred_language=row.language)
            lease = Lease(
                tenant=tenant,
                unit=unit,
                start_date=row.lease_start,
                end_date=row.lease_end,
                tenant_pays_below_aed=row.tenant_pays_below_aed,
            )
            session.add(lease)
            home_leases.append(lease)
            report.new_leases += 1
        elif (same.end_date, same.tenant_pays_below_aed, same.tenant.preferred_language) != (
            row.lease_end,
            row.tenant_pays_below_aed,
            row.language,
        ):
            same.end_date = row.lease_end
            same.tenant_pays_below_aed = row.tenant_pays_below_aed
            same.tenant.preferred_language = row.language
            report.updated_leases += 1
    return report
