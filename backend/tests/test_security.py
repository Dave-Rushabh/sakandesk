"""Attempts to get in, and to do more than a role allows."""

from datetime import timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy import text

from app.config import Settings
from app.main import app
from app.models import HistoryEvent, Staff, StaffSession, utc_now
from app.seed import DEMO_PASSWORD

OPEN_WITHOUT_SIGNING_IN = {
    "/health", "/api/auth/sign-in", "/api/auth/demo-accounts",
    "/api/intake/buildings", "/api/intake/requests",  # These two need the intake key.
}  # fmt: skip


def every_endpoint():
    for path, methods in app.openapi()["paths"].items():
        for method in methods:
            yield method, path


@pytest.mark.parametrize(("method", "path"), sorted(every_endpoint()))
def test_every_endpoint_needs_a_sign_in(visitor, method, path):
    """Also catches an endpoint that someone adds later and forgets to protect."""
    if path in OPEN_WITHOUT_SIGNING_IN:
        return
    url = path.replace("{ticket_id}", "1").replace("{draft_id}", "1")
    url = url.replace("{building_id}", "1").replace("{staff_id}", "1")
    assert visitor.request(method, url).status_code == 401


@pytest.mark.parametrize(
    ("method", "path", "allowed"),
    [
        ("get", "/api/tickets", {"agent", "manager", "admin"}),
        ("post", "/api/drafts/999/approve", {"manager", "admin"}),
        ("post", "/api/drafts/999/reject", {"manager", "admin"}),
        ("get", "/api/history", {"manager", "admin"}),
        ("get", "/api/metrics/cost", {"manager", "admin"}),
        ("get", "/api/staff", {"admin"}),
        ("post", "/api/staff", {"admin"}),
        ("patch", "/api/staff/999", {"admin"}),
        ("post", "/api/import", {"admin"}),
    ],
)
def test_roles(sign_in, method, path, allowed):
    for role in ("agent", "manager", "admin"):
        body = {"json": {}} if method == "patch" else {}
        status = sign_in(role).request(method, path, **body).status_code
        # An allowed person may still get 404 or 422 here, but never 403.
        assert (status != 403) == (role in allowed), role


def test_wrong_password_and_unknown_email_look_the_same(visitor):
    answers = [
        visitor.post("/api/auth/sign-in", json={"email": email, "password": "wrong"})
        for email in ("agent@demo.sakandesk.test", "nobody@demo.sakandesk.test")
    ]
    assert answers[0].status_code == answers[1].status_code == 401
    assert answers[0].json() == answers[1].json()


def test_account_pauses_after_five_wrong_passwords(visitor, session):
    right = {"email": "agent@demo.sakandesk.test", "password": DEMO_PASSWORD}
    for _ in range(5):
        visitor.post("/api/auth/sign-in", json={**right, "password": "wrong"})
    assert visitor.post("/api/auth/sign-in", json=right).status_code == 401
    staff = session.query(Staff).filter_by(email=right["email"]).one()
    session.refresh(staff)
    staff.locked_until = utc_now() - timedelta(seconds=1)
    session.commit()
    assert visitor.post("/api/auth/sign-in", json=right).status_code == 200


def test_signing_out_ends_the_session(sign_in):
    agent = sign_in("agent")
    assert agent.post("/api/auth/sign-out").status_code == 204
    assert agent.get("/api/tickets").status_code == 401


@pytest.mark.parametrize(("field", "hours"), [("created_at", 13), ("last_used_at", 3)])
def test_old_and_idle_sessions_end(sign_in, session, field, hours):
    agent = sign_in("agent")
    setattr(session.query(StaffSession).one(), field, utc_now() - timedelta(hours=hours))
    session.commit()
    assert agent.get("/api/tickets").status_code == 401


def test_a_stolen_database_does_not_contain_tokens_or_passwords(sign_in, session):
    agent = sign_in("agent")
    token = agent.headers["Authorization"].removeprefix("Bearer ")
    assert session.query(StaffSession).one().token_hash != token
    assert all(DEMO_PASSWORD not in x.password_hash for x in session.query(Staff))
    # The fingerprint can't be used in place of the token.
    agent.headers["Authorization"] = f"Bearer {session.query(StaffSession).one().token_hash}"
    assert agent.get("/api/tickets").status_code == 401


def test_new_person_must_choose_a_password_first(sign_in, visitor):
    person = {"email": "New@Example.com", "name": "New Person", "role": "agent"}
    temporary = "temporary-pass-1"
    admin = sign_in("admin")
    created = admin.post("/api/staff", json={**person, "temporary_password": temporary})
    assert created.status_code == 201
    assert "password" not in created.text.replace("must_change_password", "")

    login = {"email": "new@example.com", "password": temporary}
    token = visitor.post("/api/auth/sign-in", json=login).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert visitor.get("/api/tickets", headers=headers).status_code == 403
    change = {"current_password": temporary, "new_password": "my-own-password-1"}
    assert visitor.post("/api/auth/password", json=change, headers=headers).status_code == 204
    assert visitor.get("/api/tickets", headers=headers).status_code == 200


def test_switching_off_an_account_works_at_once(sign_in, session):
    agent = sign_in("agent")
    agent_id = session.query(Staff).filter_by(role="agent").one().id
    assert sign_in("admin").patch(f"/api/staff/{agent_id}", json={"is_active": False}).is_success
    assert agent.get("/api/tickets").status_code == 401


def test_admin_cannot_lock_themselves_out(sign_in, session):
    admin_id = session.query(Staff).filter_by(role="admin").one().id
    response = sign_in("admin").patch(f"/api/staff/{admin_id}", json={"role": "agent"})
    assert response.status_code == 409


def test_history_says_who_did_it(sign_in):
    sign_in("agent").post("/api/tickets/1/draft")
    manager = sign_in("manager")
    draft_id = manager.get("/api/tickets/1").json()["drafts"][-1]["id"]
    manager.post(f"/api/drafts/{draft_id}/approve")
    events = [(x["action"], x["actor"]) for x in manager.get("/api/tickets/1/history").json()]
    assert events[-3:] == [
        ("draft_written", "Aisha Rahman"),
        ("draft_approved", "Marcus Reid"),
        ("message_sent", "Marcus Reid"),
    ]


def test_failed_approval_leaves_no_history(sign_in, session):
    manager = sign_in("manager")
    draft = manager.post("/api/tickets/1/draft").json()["drafts"][-1]
    session.execute(text("UPDATE technician_slots SET is_booked = 1"))
    session.commit()
    assert manager.post(f"/api/drafts/{draft['id']}/approve").status_code == 409
    assert session.query(HistoryEvent).filter_by(action="draft_approved").count() == 0


@pytest.mark.parametrize(
    "unsafe",
    [{"service_api_key": "short", "seed_demo_data": False}, {"seed_demo_data": True}],
)
def test_production_refuses_unsafe_settings(unsafe):
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            environment="production",
            **{"service_api_key": "x" * 32, "database_url": "postgres://host/name", **unsafe},
        )
