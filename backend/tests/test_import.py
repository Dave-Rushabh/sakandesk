import csv
import io
import json
import zipfile
from datetime import date, datetime
from pathlib import Path

import pytest
from openpyxl import Workbook

from app.models import Building, Lease, Unit
from app.services.importer import COLUMNS

GOOD = {
    "building_en": "Palm View", "building_ar": "إطلالة النخيل", "floor": 5, "unit": "504",
    "tenant_name": "Sara Khan", "language": "en", "lease_start": "2026-01-01",
    "lease_end": "2099-12-31", "tenant_pays_below_aed": 500,
}  # fmt: skip
EMPTY_HOME = {**dict.fromkeys(COLUMNS, ""), "building_en": "Palm View",
              "building_ar": "إطلالة النخيل", "floor": 5, "unit": "505"}  # fmt: skip


def as_json(rows):
    return "homes.json", json.dumps(rows).encode()


def as_csv(rows):
    file = io.StringIO()
    writer = csv.DictWriter(file, COLUMNS)
    writer.writeheader()
    writer.writerows(rows)
    return "homes.csv", file.getvalue().encode("utf-8-sig")


def as_excel(rows):
    book = Workbook()
    book.active.append(COLUMNS)
    for row in rows:
        values = {**row, "unit": int(row["unit"])}  # Excel likes to turn 504 into a number.
        for day in ("lease_start", "lease_end"):
            if values[day]:
                values[day] = datetime.combine(date.fromisoformat(values[day]), datetime.min.time())
        book.active.append([values[x] for x in COLUMNS])
    file = io.BytesIO()
    book.save(file)
    return "homes.xlsx", file.getvalue()


@pytest.fixture
def upload(sign_in):
    admin = sign_in("admin")

    def send(file, check_only=False):
        params = {"check_only": check_only}
        return admin.post("/api/import", files={"file": file}, params=params)

    return send


@pytest.mark.parametrize("make", [as_json, as_csv, as_excel])
def test_every_file_type_works(upload, session, make):
    report = upload(make([GOOD, EMPTY_HOME])).json()
    assert (report["saved"], report["new_buildings"], report["new_homes"]) == (True, 1, 2)
    unit = session.query(Unit).join(Building).filter_by(name_en="Palm View").first()
    assert (unit.number, unit.leases[0].tenant.name) == ("504", "Sara Khan")


def test_check_saves_nothing(upload, session):
    report = upload(as_csv([GOOD]), check_only=True).json()
    assert (report["saved"], report["new_homes"]) == (False, 1)
    assert session.query(Building).filter_by(name_en="Palm View").count() == 0


def test_one_bad_row_stops_the_whole_import(upload, session):
    bad = {**GOOD, "unit": "601", "lease_end": "2020-01-01"}
    report = upload(as_csv([GOOD, bad])).json()
    assert (report["saved"], report["problems"][0]["row"]) == (False, 3)
    assert session.query(Building).filter_by(name_en="Palm View").count() == 0


def test_importing_again_updates_and_does_not_duplicate(upload, session):
    upload(as_csv([GOOD]))
    report = upload(as_csv([{**GOOD, "tenant_pays_below_aed": 750}])).json()
    assert (report["new_homes"], report["new_leases"], report["updated_leases"]) == (0, 0, 1)
    assert session.query(Lease).filter_by(tenant_pays_below_aed=750).count() == 1


def test_two_tenants_in_one_home_is_a_problem(upload):
    other = {**GOOD, "tenant_name": "Someone Else", "lease_start": "2026-06-01"}
    assert upload(as_csv([GOOD, other])).json()["problem_count"] == 1


@pytest.mark.parametrize(
    "file",
    [
        ("homes.js", b"process.exit()"),
        ("homes.xlsx", b"not really excel"),
        ("homes.csv", b"\xff\xfe\x00bad"),
        ("homes.csv", b"name,age\nx,1\n"),
        ("homes.json", b'{"not": "a list"}'),
        ("homes.csv", b"x" * (4 * 1024 * 1024 + 1)),
    ],
)
def test_unusable_files_are_refused(upload, file):
    assert upload(file).status_code == 422


def test_zip_bomb_is_refused(upload):
    bomb = io.BytesIO()
    with zipfile.ZipFile(bomb, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("xl/worksheets/sheet1.xml", b"0" * (90 * 1024 * 1024))
    assert upload(("homes.xlsx", bomb.getvalue())).json()["detail"].endswith("too large")


SAMPLES = Path(__file__).parents[2] / "samples"


def test_sample_file_imports(upload):
    name = "dubai-homes.xlsx"
    report = upload((name, (SAMPLES / name).read_bytes())).json()
    assert (report["saved"], report["new_buildings"], report["new_homes"]) == (True, 6, 311)


def test_sample_mistakes_are_explained_in_plain_words(upload):
    name = "homes-with-mistakes.xlsx"
    report = upload((name, (SAMPLES / name).read_bytes())).json()
    assert report["saved"] is False
    assert [(x["row"], x["problem"]) for x in report["problems"]] == [
        (4, "The lease ends before it starts"),
        (6, "Fill in all tenant columns, or leave all of them empty"),
        (8, "Write a whole number"),
        (10, "This home is in the file twice"),
        (12, "Write en or ar"),
    ]
