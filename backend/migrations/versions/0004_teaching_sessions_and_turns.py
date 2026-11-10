"""Create teaching_sessions and session_turns tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_teaching_sessions_and_turns"
down_revision: str | None = "0003_sources_and_rubrics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "teaching_sessions",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=False),
        sa.Column(
            "source_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey(
                "sources.id",
                ondelete="CASCADE",
                name=op.f("fk_teaching_sessions_source_id_sources"),
            ),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
            server_default=sa.text("'active'"),
        ),
        sa.Column(
            "comprehension_stage",
            sa.String(length=50),
            nullable=False,
            server_default=sa.text("'confused'"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_teaching_sessions")),
    )
    op.create_index(
        "ix_teaching_sessions_owner_subject_created_at",
        "teaching_sessions",
        ["owner_subject", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_teaching_sessions_source_id",
        "teaching_sessions",
        ["source_id"],
        unique=False,
    )

    op.create_table(
        "session_turns",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "session_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey(
                "teaching_sessions.id",
                ondelete="CASCADE",
                name=op.f("fk_session_turns_session_id_teaching_sessions"),
            ),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=50), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "flagged_jargon",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column(
            "input_mode",
            sa.String(length=20),
            nullable=False,
            server_default=sa.text("'text'"),
        ),
        sa.Column("turn_order", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_session_turns")),
    )
    op.create_index(
        "ix_session_turns_session_id_turn_order",
        "session_turns",
        ["session_id", "turn_order"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_session_turns_session_id_turn_order", table_name="session_turns")
    op.drop_table("session_turns")
    op.drop_index("ix_teaching_sessions_source_id", table_name="teaching_sessions")
    op.drop_index("ix_teaching_sessions_owner_subject_created_at", table_name="teaching_sessions")
    op.drop_table("teaching_sessions")
