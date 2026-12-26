"""Who may call the API, and what each person may do.

Node equivalent: Express middlewares that run before the route.

1. `require_service_key` identifies our own website.
2. `require_intake_key` identifies the property company's website. It can send requests, and
   read one request only together with that request's secret link.
3. `require(permission)` identifies the signed-in person and checks their role.
"""

import base64
import hashlib
import hmac
import secrets
from datetime import timedelta
from enum import StrEnum
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionDep
from app.models import Role, Staff, StaffSession, utc_now

# ---- Keys: which program is calling ------------------------------------------------


def key_matches(given: str | None, expected: str) -> bool:
    # compare_digest takes the same time for any wrong key, so timing reveals nothing.
    return secrets.compare_digest((given or "").encode(), expected.encode())


def require_service_key(x_api_key: Annotated[str | None, Header()] = None) -> None:
    expected = get_settings().service_api_key.get_secret_value()
    if not expected:  # Allowed in development only; config.py enforces that.
        return
    if not key_matches(x_api_key, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or wrong X-API-Key header")


def require_intake_key(x_intake_key: Annotated[str | None, Header()] = None) -> None:
    expected = get_settings().intake_api_key.get_secret_value()
    if not expected:  # No key means the door is closed, not open.
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Website requests are switched off")
    if not key_matches(x_intake_key, expected):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Missing or wrong X-Intake-Key header")


# ---- The tenant's secret link ------------------------------------------------------


def track_token(ticket_id: int) -> str:
    """Make the secret part of a tenant's link, for example "8-Zq3...".

    It is signed with our key, not stored. A stolen database therefore contains no links, and
    nobody can guess the link of ticket 9 from the link of ticket 8.
    """
    key = get_settings().intake_api_key.get_secret_value().encode()
    signature = hmac.new(key, f"track:{ticket_id}".encode(), hashlib.sha256).digest()
    return f"{ticket_id}-{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def ticket_id_from_token(token: str) -> int | None:
    number = token.partition("-")[0]
    if not (number.isascii() and number.isdigit() and len(number) < 10):
        return None
    ticket_id = int(number)
    return ticket_id if key_matches(token, track_token(ticket_id)) else None


# ---- Passwords ---------------------------------------------------------------------

hasher = PasswordHasher()  # Argon2id, slow on purpose so stolen hashes are hard to guess.
UNKNOWN_PERSON_HASH = hasher.hash(secrets.token_urlsafe())


def password_matches(password: str, password_hash: str) -> bool:
    try:
        return hasher.verify(password_hash, password)
    except VerificationError:
        return False


def refuse_in_public_demo() -> None:
    """Everyone shares the same accounts in the public demo, so nobody may change them."""
    if get_settings().public_demo:
        raise HTTPException(status.HTTP_423_LOCKED, "Switched off in the public demo")


# ---- Roles: what a person may do ---------------------------------------------------


class Permission(StrEnum):
    HANDLE_REQUESTS = "handle_requests"  # See, add and sort requests, and write drafts.
    REVIEW_REPLIES = "review_replies"  # Approve or reject. Approving books a visit.
    SEE_HISTORY = "see_history"
    SEE_COSTS = "see_costs"
    IMPORT_DATA = "import_data"
    MANAGE_STAFF = "manage_staff"


AGENT = {Permission.HANDLE_REQUESTS}
MANAGER = AGENT | {Permission.REVIEW_REPLIES, Permission.SEE_HISTORY, Permission.SEE_COSTS}
ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.AGENT: AGENT,
    Role.MANAGER: MANAGER,
    Role.ADMIN: MANAGER | {Permission.IMPORT_DATA, Permission.MANAGE_STAFF},
}

# ---- Sessions: who is signed in ----------------------------------------------------

SESSION_LENGTH = timedelta(hours=12)
IDLE_LIMIT = timedelta(hours=2)


def fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def find_session(session: Session, authorization: str | None) -> StaffSession:
    """Find the signed-in person from the Authorization header, or answer 401."""
    scheme, _, token = (authorization or "").partition(" ")
    found = session.get(StaffSession, fingerprint(token)) if scheme == "Bearer" else None
    now = utc_now()
    if (
        found is None
        or not found.staff.is_active
        or now - found.created_at > SESSION_LENGTH
        or now - found.last_used_at > IDLE_LIMIT
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Please sign in")
    return found


def current_session(
    session: SessionDep, authorization: Annotated[str | None, Header()] = None
) -> StaffSession:
    found = find_session(session, authorization)
    if utc_now() - found.last_used_at > timedelta(minutes=5):  # Saves a write on every request.
        found.last_used_at = utc_now()
        session.commit()
    return found


CurrentSession = Annotated[StaffSession, Depends(current_session)]


def require(permission: Permission):
    """Build a dependency for one permission: `staff: Annotated[Staff, Depends(require(...))]`.

    A function that returns a function, like `requireRole("admin")` in Express.
    """

    def check(signed_in: CurrentSession) -> Staff:
        staff = signed_in.staff
        if staff.must_change_password:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Choose a new password first")
        if permission not in ROLE_PERMISSIONS[staff.role]:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role doesn't allow this")
        return staff

    return check


RequestHandler = Annotated[Staff, Depends(require(Permission.HANDLE_REQUESTS))]
Reviewer = Annotated[Staff, Depends(require(Permission.REVIEW_REPLIES))]
HistoryReader = Annotated[Staff, Depends(require(Permission.SEE_HISTORY))]
CostReader = Annotated[Staff, Depends(require(Permission.SEE_COSTS))]
Importer = Annotated[Staff, Depends(require(Permission.IMPORT_DATA))]
StaffManager = Annotated[Staff, Depends(require(Permission.MANAGE_STAFF))]
