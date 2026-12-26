"""Runs the real migrations, on a new SQLite file or on TEST_POSTGRES_URL when it is set."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError


def alembic(url: str, *arguments: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "alembic", *arguments],
        cwd=Path(__file__).parent.parent,
        env={**os.environ, "DATABASE_URL": url},
        capture_output=True,
        text=True,
    )


def test_migrations_match_the_models_and_protect_history(tmp_path):
    url = os.environ.get("TEST_POSTGRES_URL") or f"sqlite:///{tmp_path}/test.db"
    assert alembic(url, "upgrade", "head").returncode == 0
    check = alembic(url, "check")  # Fails when someone changes a model without a migration.
    assert check.returncode == 0, check.stdout + check.stderr

    engine = create_engine(url)
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO history (created_at, action, details) "
                "VALUES ('2026-01-01', 'signed_in', '{}')"
            )  # fmt: skip
        )
    for change in ("UPDATE history SET actor = 'someone else'", "DELETE FROM history"):
        with pytest.raises(DBAPIError), engine.begin() as connection:
            connection.execute(text(change))
