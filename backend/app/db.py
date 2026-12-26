"""Database connection.

Node equivalent: the file where you create your Prisma client or Mongoose connection.
"""

from collections.abc import Iterator
from datetime import UTC, datetime
from enum import Enum
from typing import Annotated

from fastapi import Depends
from sqlalchemy import DateTime, Engine, TypeDecorator, create_engine
from sqlalchemy import Enum as SqlEnum
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


def connection_url(url: str) -> str:
    """Hosts give "postgres://..." or "postgresql://...". SQLAlchemy also wants the driver."""
    scheme, _, rest = url.partition("://")
    return f"postgresql+psycopg://{rest}" if scheme in ("postgres", "postgresql") else url


def make_engine(url: str) -> Engine:
    url = connection_url(url)
    if url.startswith("sqlite"):
        # SQLite refuses to be used from several threads unless told otherwise.
        options = {"connect_args": {"check_same_thread": False}}
    else:
        # Hosted databases put a "pooler" in front, which hands each transaction to any free
        # connection. Prepared statements belong to one connection, so switch them off.
        options = {"connect_args": {"prepare_threshold": None}}
    return create_engine(url, pool_pre_ping=True, **options)


engine = make_engine(get_settings().database_url)
SessionLocal = sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Every table class inherits from this."""

    # Store enums as plain text ("cooling"), so adding a value later needs no migration.
    type_annotation_map = {
        Enum: SqlEnum(
            Enum, native_enum=False, length=40, values_callable=lambda e: [x.value for x in e]
        )
    }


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


def get_session_factory() -> sessionmaker[Session]:
    """For work that continues after the response has been sent."""
    return SessionLocal


# Endpoints write `session: SessionDep` and FastAPI fills it in.
SessionDep = Annotated[Session, Depends(get_session)]
SessionFactoryDep = Annotated[sessionmaker[Session], Depends(get_session_factory)]
