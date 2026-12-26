"""Database connection.

Node equivalent: the file where you create your Prisma client or Mongoose connection.
"""

from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Annotated

from fastapi import Depends
from sqlalchemy import DateTime, TypeDecorator, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

database_url = get_settings().database_url
# SQLite refuses to be used from several threads unless told otherwise.
connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class inherits from this."""


class UtcDateTime(TypeDecorator):
    """Always store UTC, and always give UTC back (SQLite forgets time zones)."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect):
        return value.astimezone(UTC) if value else None

    def process_result_value(self, value: datetime | None, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def get_session() -> Iterator[Session]:
    """Open a session for one request and close it afterwards.

    `yield` hands the session to the endpoint. When the endpoint is done, Python comes
    back here and leaves the `with` block, which closes it (like try/finally in JS).
    """
    with SessionLocal() as session:
        yield session


# Endpoints write `session: SessionDep` and FastAPI fills it in.
SessionDep = Annotated[Session, Depends(get_session)]
