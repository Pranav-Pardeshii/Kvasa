"""Add evaluation columns to teaching_sessions and create user_profiles table."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0005_eval_user_profiles"
down_revision: str | None = "0004_teaching_sessions_and_turns"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add evaluation columns to teaching_sessions
    op.add_column("teaching_sessions", sa.Column("accuracy_score", sa.Integer(), nullable=True))
    op.add_column("teaching_sessions", sa.Column("clarity_score", sa.Integer(), nullable=True))
    op.add_column(
        "teaching_sessions", sa.Column("jargon_simplicity_score", sa.Integer(), nullable=True)
    )
    op.add_column("teaching_sessions", sa.Column("completeness_score", sa.Integer(), nullable=True))
    op.add_column("teaching_sessions", sa.Column("overall_score", sa.Integer(), nullable=True))
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "covered_points",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "missed_points",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column("teaching_sessions", sa.Column("feedback_summary", sa.Text(), nullable=True))
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "xp_awarded",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column("evaluated_at", sa.DateTime(timezone=True), nullable=True),
    )

    # Create user_profiles table
    op.create_table(
        "user_profiles",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=False),
        sa.Column("xp", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("student_level", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("streak_days", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("sessions_completed", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("concepts_mastered", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_profiles")),
        sa.UniqueConstraint("owner_subject", name=op.f("uq_user_profiles_owner_subject")),
    )
    op.create_index(
        "ix_user_profiles_owner_subject",
        "user_profiles",
        ["owner_subject"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_user_profiles_owner_subject", table_name="user_profiles")
    op.drop_table("user_profiles")

    op.drop_column("teaching_sessions", "evaluated_at")
    op.drop_column("teaching_sessions", "xp_awarded")
    op.drop_column("teaching_sessions", "feedback_summary")
    op.drop_column("teaching_sessions", "missed_points")
    op.drop_column("teaching_sessions", "covered_points")
    op.drop_column("teaching_sessions", "overall_score")
    op.drop_column("teaching_sessions", "completeness_score")
    op.drop_column("teaching_sessions", "jargon_simplicity_score")
    op.drop_column("teaching_sessions", "clarity_score")
    op.drop_column("teaching_sessions", "accuracy_score")
