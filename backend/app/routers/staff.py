"""Admins add people, change roles and switch accounts off. Accounts are never deleted."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError

from app.db import SessionDep
from app.models import Action, Staff, StaffSession
from app.schemas import StaffCreate, StaffOut, StaffUpdate
from app.security import StaffManager, hasher, refuse_in_public_demo
from app.services.history import record

router = APIRouter(prefix="/api/staff", tags=["staff"])


@router.get("")
def list_staff(session: SessionDep, _admin: StaffManager) -> list[StaffOut]:
    return session.scalars(select(Staff).order_by(Staff.is_active.desc(), Staff.name)).all()


@router.post("", status_code=201, dependencies=[Depends(refuse_in_public_demo)])
def add_staff(body: StaffCreate, session: SessionDep, admin: StaffManager) -> StaffOut:
    person = Staff(
        email=body.email,
        name=body.name,
        role=body.role,
        password_hash=hasher.hash(body.temporary_password),
    )
    session.add(person)
    record(session, Action.STAFF_ADDED, staff=admin, person=body.name, role=body.role)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Someone already uses this email") from None
    return person


@router.patch("/{staff_id}", dependencies=[Depends(refuse_in_public_demo)])
def update_staff(
    staff_id: int, body: StaffUpdate, session: SessionDep, admin: StaffManager
) -> StaffOut:
    if staff_id == admin.id:
        # Also means that there is always at least one admin left.
        raise HTTPException(409, "Ask another admin to change your own account")
    person = session.get(Staff, staff_id)
    if person is None:
        raise HTTPException(404, "Person not found")

    changes = body.model_dump(exclude_none=True)
    if password := changes.pop("temporary_password", None):  # := assigns and tests in one step
        person.password_hash = hasher.hash(password)
        person.must_change_password = True
        person.failed_sign_ins = 0
        person.locked_until = None
        record(session, Action.PASSWORD_RESET, staff=admin, person=person.name)
    if changes:
        for field, value in changes.items():
            setattr(person, field, value)
        record(session, Action.STAFF_CHANGED, staff=admin, person=person.name, **changes)
    # Any change signs the person out, so an old role can't stay in use.
    session.execute(delete(StaffSession).where(StaffSession.staff_id == person.id))
    session.commit()
    return person
