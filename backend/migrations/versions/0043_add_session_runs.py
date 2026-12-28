"""Add session runs.

A turn is queued here and a worker process claims it, so the API process that
accepted the message no longer runs the agent. A row exists only while its turn
is queued or running.

Revision ID: 0043_add_session_runs
Revises: 0042_remove_active_session_runs
Create Date: 2026-12-28 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0043_add_session_runs"
down_revision: str | Sequence[str] | None = "0042_remove_active_session_runs"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "session_runs",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=True,
        ),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column("model_id", sa.Text(), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["session_id"], ["sessions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("session_id"),
    )
    op.create_index(
        "ix_session_runs_created_at", "session_runs", ["created_at"], unique=False
    )


def downgrade() -> None:
    op.drop_index("ix_session_runs_created_at", table_name="session_runs")
    op.drop_table("session_runs")
