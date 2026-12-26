"""Tells Alembic where the database is and what it should look like."""

from alembic import context

from app import models  # noqa: F401  (importing it registers the tables)
from app.db import Base, UtcDateTime, engine


def render_item(kind, item, _autogen_context):
    # Write a plain SQLAlchemy type into migrations, so they don't depend on our code.
    if kind == "type" and isinstance(item, UtcDateTime):
        return "sa.DateTime(timezone=True)"
    return False


with engine.connect() as connection:
    context.configure(
        connection=connection,
        target_metadata=Base.metadata,
        render_item=render_item,
        render_as_batch=connection.dialect.name == "sqlite",
    )
    with context.begin_transaction():
        context.run_migrations()
