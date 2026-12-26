"""Shared test set-up. pytest finds this file by its name.

A fixture is like Jest's beforeEach, but a test asks for it by naming it as an argument.
"""

import os
from functools import partial

import argon2

# Hashing is slow on purpose. Tests use a fast version, or they would take a minute.
argon2.PasswordHasher = partial(argon2.PasswordHasher, time_cost=1, memory_cost=8, parallelism=1)

# Set before the app is imported, so tests never touch your real database or API key.
os.environ.update(
    ANTHROPIC_API_KEY="",
    SERVICE_API_KEY="",
    INTAKE_API_KEY="intake-test-key",
    DATABASE_URL="sqlite://",
    ENVIRONMENT="development",
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Base, get_session, get_session_factory  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import DEMO_PASSWORD, seed  # noqa: E402


@pytest.fixture
def session():
    """A fresh in-memory database with demo data for each test."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with sessionmaker(engine, expire_on_commit=False)() as session:
        seed(session)
        yield session


@pytest.fixture
def visitor(session):
    """A caller who has not signed in."""
    app.dependency_overrides[get_session] = lambda: session
    app.dependency_overrides[get_session_factory] = lambda: sessionmaker(
        session.get_bind(), expire_on_commit=False
    )
    yield TestClient(app)  # No `with`, so the real start-up code doesn't run.
    app.dependency_overrides.clear()


@pytest.fixture
def sign_in(visitor):
    """sign_in("agent") gives a separate signed-in browser for that role."""

    def as_role(role: str) -> TestClient:
        body = {"email": f"{role}@demo.sakandesk.test", "password": DEMO_PASSWORD}
        token = visitor.post("/api/auth/sign-in", json=body).json()["token"]
        return TestClient(app, headers={"Authorization": f"Bearer {token}"})

    return as_role


@pytest.fixture
def client(sign_in):
    return sign_in("manager")


@pytest.fixture
def with_api_key(monkeypatch):
    """Leave demo mode. Tests that use this must also replace the Claude client."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()
