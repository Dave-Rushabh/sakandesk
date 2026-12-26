"""Shared test set-up. pytest finds this file by its name.

A fixture is like Jest's beforeEach, but a test asks for it by naming it as an argument.
"""

import os

# Set before the app is imported, so tests never touch your real database or API key.
os.environ.update(
    ANTHROPIC_API_KEY="", SERVICE_API_KEY="", DATABASE_URL="sqlite://", ENVIRONMENT="development"
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import Base, get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed  # noqa: E402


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
def client(session):
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)  # No `with`, so the real start-up code doesn't run.
    app.dependency_overrides.clear()


@pytest.fixture
def with_api_key(monkeypatch):
    """Leave demo mode. Tests that use this must also replace the Claude client."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    get_settings.cache_clear()
    yield
    monkeypatch.undo()
    get_settings.cache_clear()
