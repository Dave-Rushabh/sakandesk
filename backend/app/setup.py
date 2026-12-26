"""Gets the database ready when the app starts: tables, demo data, and the demo's daily reset."""

from datetime import timedelta
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import Connection, Engine, func, select, text
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import HistoryEvent, Staff, Ticket, utc_now
from app.seed import DEMO_STAFF, seed

DEMO_LASTS = timedelta(days=1)
LOCK_NUMBER = 20261226  # Any number, as long as every copy of the app uses the same one.


def prepare_database(engine: Engine, settings: Settings) -> None:
    """Safe when several copies of the app start at the same moment, as they do on Vercel.

    Everything happens in one transaction: it all works, or nothing has changed.
    """
    config = Config(Path(__file__).parent.parent / "alembic.ini")
    with engine.begin() as connection:
        if connection.dialect.name == "postgresql":
            # The first copy gets the lock. The others wait here until its transaction ends.
            connection.execute(select(func.pg_advisory_xact_lock(LOCK_NUMBER)))
        config.attributes["connection"] = connection  # Used by migrations/env.py.
        command.upgrade(config, "head")  # Like `prisma migrate deploy`.
        if settings.public_demo and demo_is_old(connection):
            start_again(connection, config)
        if settings.seed_demo_data:
            with Session(connection) as session:
                seed(session)


def demo_is_old(connection: Connection) -> bool:
    """True after a day, and only when every account is one of our invented people.

    That second check protects a real database if someone sets ENVIRONMENT=demo by mistake.
    """
    emails = set(connection.scalars(select(Staff.email)))
    started = connection.scalar(select(func.min(HistoryEvent.created_at)))
    return (
        emails == {email for email, _, _ in DEMO_STAFF}
        and started is not None
        and utc_now() - started > DEMO_LASTS
    )


def start_again(connection: Connection, config: Config) -> None:
    """Remove yesterday's visitors' data. History can't be deleted, so rebuild the tables."""
    last_ticket = connection.scalar(select(func.max(Ticket.id))) or 0
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    if connection.dialect.name == "postgresql":
        # Never use a ticket number twice, or yesterday's private link would open a new ticket.
        connection.execute(text(f"ALTER SEQUENCE tickets_id_seq RESTART WITH {last_ticket + 1:d}"))
