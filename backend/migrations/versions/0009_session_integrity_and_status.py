"""Add session node_status, evaluating_started_at, and unique turn_order constraint."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009_session_integrity_status"
down_revision: str | None = "0008_epistemic_verification"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "teaching_sessions",
        sa.Column("node_status", sa.String(length=50), nullable=True),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column("evaluating_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_unique_constraint(
        "uq_session_turns_session_id_turn_order",
        "session_turns",
        ["session_id", "turn_order"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_session_turns_session_id_turn_order",
        "session_turns",
        type_="unique",
    )
    op.drop_column("teaching_sessions", "evaluating_started_at")
    op.drop_column("teaching_sessions", "node_status")
