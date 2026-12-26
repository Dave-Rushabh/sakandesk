"""Starting the app: several copies at once, and the public demo's rules and daily reset."""

import os
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine, func, select, text, update
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import connection_url, make_engine
from app.models import HistoryEvent, Staff, Ticket, utc_now
from app.setup import prepare_database

SAFE = {
    "service_api_key": "s" * 32,
    "intake_api_key": "i" * 32,
    "database_url": "postgres://user:password@host/name",
}


def settings(**changes) -> Settings:
    return Settings(_env_file=None, **{**SAFE, "environment": "demo", **changes})


@pytest.fixture
def engine(tmp_path):
    """An empty database: PostgreSQL when TEST_POSTGRES_URL is set, otherwise SQLite."""
    server = os.environ.get("TEST_POSTGRES_URL")
    if not server:
        yield make_engine(f"sqlite:///{tmp_path}/test.db")
        return
    name = f"test_{uuid4().hex}"
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    engine = make_engine(f"{server.rpartition('/')[0]}/{name}")
    yield engine
    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name}"))


def move_clock(monkeypatch, days: int) -> None:
    """History can't be changed, so move the clock forward instead."""
    later = utc_now() + timedelta(days=days)
    monkeypatch.setattr("app.setup.utc_now", lambda: later)


def count(engine, table) -> int:
    with Session(engine) as session:
        return session.scalar(select(func.count()).select_from(table))


@pytest.mark.skipif("TEST_POSTGRES_URL" not in os.environ, reason="SQLite has no such lock")
def test_five_copies_can_start_at_the_same_moment(engine):
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda _: prepare_database(engine, settings()), range(5)))
    assert count(engine, Staff) == 3
    assert count(engine, Ticket) == 7


def test_demo_starts_again_after_a_day_and_not_before(engine, monkeypatch):
    prepare_database(engine, settings())
    with Session(engine) as session:
        ticket = session.scalars(select(Ticket)).first()
        session.add(Ticket(tenant_id=ticket.tenant_id, unit_id=ticket.unit_id, text="A visitor"))
        session.commit()
        last_id = session.scalar(select(func.max(Ticket.id)))
    prepare_database(engine, settings())
    assert count(engine, Ticket) == 8

    move_clock(monkeypatch, days=2)
    prepare_database(engine, settings())
    assert count(engine, Ticket) == 7
    if engine.dialect.name == "postgresql":  # An old private link must not open a new ticket.
        with Session(engine) as session:
            assert session.scalar(select(func.min(Ticket.id))) > last_id


def test_a_database_with_real_staff_is_never_cleared(engine, monkeypatch):
    prepare_database(engine, settings())
    with Session(engine) as session:
        session.execute(update(Staff).where(Staff.id == 1).values(email="real@company.ae"))
        session.commit()
    before = count(engine, HistoryEvent)
    move_clock(monkeypatch, days=400)
    prepare_database(engine, settings())
    assert count(engine, HistoryEvent) == before


def test_only_the_demo_starts_again(engine, monkeypatch):
    prepare_database(engine, settings(environment="development"))
    before = count(engine, HistoryEvent)
    move_clock(monkeypatch, days=2)
    prepare_database(engine, settings(environment="development"))
    assert count(engine, HistoryEvent) == before


@pytest.mark.parametrize(
    "unsafe",
    [
        {"service_api_key": "short"},
        {"intake_api_key": "short"},
        {"database_url": "sqlite:///./sakandesk.db"},
    ],
)
def test_demo_refuses_unsafe_settings(unsafe):
    with pytest.raises(ValidationError):
        settings(**unsafe)


def test_database_addresses_from_hosts_work():
    assert connection_url("postgres://a:b@c/d?sslmode=require").startswith("postgresql+psycopg://a")
    assert connection_url("postgresql://a:b@c/d") == "postgresql+psycopg://a:b@c/d"
    assert connection_url("postgresql+psycopg://a:b@c/d") == "postgresql+psycopg://a:b@c/d"
    assert connection_url("sqlite:///./x.db") == "sqlite:///./x.db"


# ---- What visitors can't do ----


@pytest.fixture
def public_demo(monkeypatch):
    demo = get_settings().model_copy(update={"environment": "demo"})
    for module in ("app.security", "app.routers.auth"):
        monkeypatch.setattr(f"{module}.get_settings", lambda: demo)


def test_visitors_cannot_change_the_shared_accounts(sign_in, public_demo):
    admin = sign_in("admin")
    new = {
        "name": "New",
        "email": "new@x.ae",
        "role": "agent",
        "temporary_password": "long enough 1",
    }
    passwords = {"current_password": "sakandesk-demo-2026", "new_password": "something else 1"}
    assert admin.post("/api/staff", json=new).status_code == 423
    assert admin.patch("/api/staff/1", json={"is_active": False}).status_code == 423
    assert admin.post("/api/auth/password", json=passwords).status_code == 423


def test_visitors_can_check_a_file_but_not_save_it(sign_in, public_demo):
    admin = sign_in("admin")
    file = {"file": ("homes.csv", b"building,unit\nA,1\n")}
    assert admin.post("/api/import?check_only=true", files=file).status_code != 423
    assert admin.post("/api/import?check_only=false", files=file).status_code == 423


def test_wrong_passwords_do_not_pause_a_shared_account(visitor, sign_in, public_demo):
    body = {"email": "agent@demo.sakandesk.test", "password": "wrong"}
    for _ in range(6):
        assert visitor.post("/api/auth/sign-in", json=body).status_code == 401
    assert sign_in("agent").get("/api/auth/me").status_code == 200


def test_demo_accounts_are_shown_in_the_public_demo(visitor, public_demo):
    assert len(visitor.get("/api/auth/demo-accounts").json()) == 3
