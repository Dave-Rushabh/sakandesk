"""chat: messages between tenants and the team, and solved requests

Revision: 0003
Follows: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticket_id", sa.Integer(), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("author", sa.String(length=40), nullable=False),
        sa.Column("staff_id", sa.Integer(), sa.ForeignKey("staff.id")),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_messages_ticket_id", "messages", ["ticket_id"])
    # server_default fills the rows that already exist.
    op.add_column(
        "tickets",
        sa.Column("has_new_message", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column("tickets", sa.Column("solved_at", sa.DateTime(timezone=True)))
    op.add_column(
        "drafts", sa.Column("edited", sa.Boolean(), nullable=False, server_default=sa.false())
    )


def downgrade() -> None:
    with op.batch_alter_table("drafts") as table:
        table.drop_column("edited")
    with op.batch_alter_table("tickets") as table:
        table.drop_column("solved_at")
        table.drop_column("has_new_message")
    op.drop_table("messages")
