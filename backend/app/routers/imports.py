"""Upload a file of homes and leases. First a check that saves nothing, then the real import."""

from typing import Annotated

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.db import SessionDep
from app.models import Action
from app.schemas import ImportReport
from app.security import Importer, refuse_in_public_demo
from app.services.history import record
from app.services.importer import MAX_BYTES, ImportFileError, import_file

router = APIRouter(prefix="/api/import", tags=["import"])


@router.post("")
def import_homes(
    session: SessionDep,
    staff: Importer,
    file: Annotated[UploadFile, File()],
    check_only: bool = True,
) -> ImportReport:
    if not check_only:
        refuse_in_public_demo()  # Visitors can check a file, but not fill the demo with it.
    content = file.file.read(MAX_BYTES + 1)  # Never read more than needed to say "too large".
    try:
        # no_autoflush: nothing is sent to the database until we know that the file is good.
        with session.no_autoflush:
            report = import_file(session, file.filename or "", content)
    except ImportFileError as error:
        session.rollback()
        raise HTTPException(422, str(error)) from error
    if check_only or report.problem_count:
        session.rollback()
        return report
    counts = report.model_dump(include={"new_buildings", "new_homes", "new_leases"})
    record(
        session, Action.DATA_IMPORTED, staff=staff, updated_leases=report.updated_leases, **counts
    )
    session.commit()
    report.saved = True
    return report
