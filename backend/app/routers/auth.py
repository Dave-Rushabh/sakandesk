"""Signing in and out.

The website receives a random token and keeps it in a cookie that scripts can't read.
We keep only its fingerprint, so signing out or losing access works immediately, which a
JWT can't do on its own.
"""

import secrets
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, func, select, update

from app.config import get_settings
from app.db import SessionDep
from app.models import Action, Staff, StaffSession, Ticket, utc_now
from app.schemas import DemoAccountOut, MeOut, PasswordChange, SignedInOut, SignIn, StaffOut
from app.security import (
    ROLE_PERMISSIONS,
    SESSION_LENGTH,
    UNKNOWN_PERSON_HASH,
    CurrentSession,
    fingerprint,
    hasher,
    password_matches,
    refuse_in_public_demo,
)
from app.seed import DEMO_PASSWORD, DEMO_STAFF
from app.services.claude_client import limit_reached
from app.services.history import record

router = APIRouter(prefix="/api/auth", tags=["signing in"])

MAX_FAILED = 5
LOCK_TIME = timedelta(minutes=15)
# One message for every reason, so nobody can find out which emails have an account.
REFUSED = "The email or password is wrong, or the account is paused after too many tries"


@router.get("/demo-accounts")
def demo_accounts() -> list[DemoAccountOut]:
    """Shown on the sign-in page of a demo. Always empty in production."""
    settings = get_settings()
    if settings.environment == "production" or not settings.seed_demo_data:
        return []
    return [
        DemoAccountOut(email=email, name=name, role=role, password=DEMO_PASSWORD)
        for email, name, role in DEMO_STAFF
    ]


@router.post("/sign-in")
def sign_in(body: SignIn, session: SessionDep) -> SignedInOut:
    refused = HTTPException(status.HTTP_401_UNAUTHORIZED, REFUSED)
    staff = session.scalar(select(Staff).where(Staff.email == body.email))
    # Always check a password, even for an unknown email, so both take the same time.
    correct = password_matches(body.password, staff.password_hash if staff else UNKNOWN_PERSON_HASH)
    now = utc_now()
    if staff is None or not staff.is_active or (staff.locked_until and staff.locked_until > now):
        raise refused
    if not correct:
        if get_settings().public_demo:  # Or one visitor could lock everyone else out.
            raise refused
        # The database adds the 1 itself, so many tries at the same moment are all counted.
        failed = session.scalar(
            update(Staff)
            .where(Staff.id == staff.id)
            .values(failed_sign_ins=Staff.failed_sign_ins + 1)
            .returning(Staff.failed_sign_ins)
        )
        if failed >= MAX_FAILED:
            session.execute(
                update(Staff)
                .where(Staff.id == staff.id)
                .values(failed_sign_ins=0, locked_until=now + LOCK_TIME)
            )
        record(session, Action.SIGN_IN_FAILED, staff=staff, paused=failed >= MAX_FAILED)
        session.commit()
        raise refused

    token = secrets.token_urlsafe(32)
    staff.failed_sign_ins = 0
    staff.locked_until = None
    session.execute(
        delete(StaffSession).where(
            StaffSession.staff_id == staff.id, StaffSession.created_at < now - SESSION_LENGTH
        )
    )
    session.add(StaffSession(token_hash=fingerprint(token), staff_id=staff.id))
    record(session, Action.SIGNED_IN, staff=staff)
    session.commit()
    return SignedInOut(token=token, max_age_seconds=int(SESSION_LENGTH.total_seconds()))


@router.post("/sign-out", status_code=204)
def sign_out(signed_in: CurrentSession, session: SessionDep) -> None:
    record(session, Action.SIGNED_OUT, staff=signed_in.staff)
    session.delete(signed_in)
    session.commit()


@router.get("/me")
def me(signed_in: CurrentSession, session: SessionDep) -> MeOut:
    staff = signed_in.staff
    return MeOut(
        **StaffOut.model_validate(staff).model_dump(),
        permissions=sorted(ROLE_PERMISSIONS[staff.role]),
        new_messages=session.scalar(
            select(func.count(Ticket.id)).where(Ticket.has_new_message.is_(True))
        ),
        demo_mode=get_settings().demo_mode,
        # Demo mode costs nothing, so it never reaches the limit.
        ai_limit_reached=not get_settings().demo_mode and limit_reached(session),
    )


@router.post("/password", status_code=204, dependencies=[Depends(refuse_in_public_demo)])
def change_password(body: PasswordChange, signed_in: CurrentSession, session: SessionDep) -> None:
    staff = signed_in.staff
    if not password_matches(body.current_password, staff.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The current password is wrong")
    if body.new_password == body.current_password:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Choose a different password")
    staff.password_hash = hasher.hash(body.new_password)
    staff.must_change_password = False
    # Sign out every other browser, in case someone else knew the old password.
    session.execute(
        delete(StaffSession).where(
            StaffSession.staff_id == staff.id, StaffSession.token_hash != signed_in.token_hash
        )
    )
    record(session, Action.PASSWORD_CHANGED, staff=staff)
    session.commit()
