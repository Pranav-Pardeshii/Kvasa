"""Epistemic verification refactor: topic_hooks, director/judge state, drop XP/percentages."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0008_epistemic_verification"
down_revision: str | None = "0007_pillar_mastery"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Drop user_profiles table (replaced by real-time SQL VaultTelemetry)
    op.drop_index("ix_user_profiles_owner_subject", table_name="user_profiles")
    op.drop_table("user_profiles")

    # 2. Rubrics: add topic_hooks JSONB
    op.add_column(
        "rubrics",
        sa.Column(
            "topic_hooks",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )

    # 3. TeachingSessions: drop percentage & XP columns, add epistemic state columns
    op.drop_column("teaching_sessions", "accuracy_score")
    op.drop_column("teaching_sessions", "clarity_score")
    op.drop_column("teaching_sessions", "jargon_simplicity_score")
    op.drop_column("teaching_sessions", "completeness_score")
    op.drop_column("teaching_sessions", "overall_score")
    op.drop_column("teaching_sessions", "xp_awarded")
    op.drop_column("teaching_sessions", "covered_points")
    op.drop_column("teaching_sessions", "missed_points")

    op.add_column(
        "teaching_sessions",
        sa.Column(
            "pillar_states",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column("misconception_caught", sa.Text(), nullable=True),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "unresolved_jargon",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "stress_test_passed",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "ready_to_verify",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "matched_prior_nodes",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "referenced_prior_node_ids",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )

    # 4. ConceptNodes: drop mastery_score & embedding, rename mastered_pillar_indices, migrate statuses
    op.drop_column("concept_nodes", "mastery_score")
    op.drop_column("concept_nodes", "embedding")
    op.alter_column(
        "concept_nodes",
        "mastered_pillar_indices",
        new_column_name="verified_pillar_indices",
    )

    op.execute(
        sa.text(
            """
            UPDATE concept_nodes
            SET status = CASE status
                WHEN 'mastered' THEN 'grounded'
                WHEN 'partial' THEN 'forming'
                WHEN 'misconception' THEN 'misaligned'
                ELSE status
            END
            """
        )
    )
    op.alter_column(
        "concept_nodes",
        "status",
        existing_type=sa.String(length=50),
        existing_nullable=False,
        server_default=sa.text("'forming'"),
    )


def downgrade() -> None:
    # 4. Revert ConceptNodes
    op.alter_column(
        "concept_nodes",
        "status",
        existing_type=sa.String(length=50),
        existing_nullable=False,
        server_default=sa.text("'partial'"),
    )
    op.execute(
        sa.text(
            """
            UPDATE concept_nodes
            SET status = CASE status
                WHEN 'grounded' THEN 'mastered'
                WHEN 'synthesized' THEN 'mastered'
                WHEN 'forming' THEN 'partial'
                WHEN 'misaligned' THEN 'misconception'
                ELSE status
            END
            """
        )
    )
    op.alter_column(
        "concept_nodes",
        "verified_pillar_indices",
        new_column_name="mastered_pillar_indices",
    )
    op.add_column(
        "concept_nodes",
        sa.Column(
            "embedding",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "concept_nodes",
        sa.Column(
            "mastery_score",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )

    # 3. Revert TeachingSessions
    op.drop_column("teaching_sessions", "referenced_prior_node_ids")
    op.drop_column("teaching_sessions", "matched_prior_nodes")
    op.drop_column("teaching_sessions", "ready_to_verify")
    op.drop_column("teaching_sessions", "stress_test_passed")
    op.drop_column("teaching_sessions", "unresolved_jargon")
    op.drop_column("teaching_sessions", "misconception_caught")
    op.drop_column("teaching_sessions", "pillar_states")

    op.add_column(
        "teaching_sessions",
        sa.Column(
            "missed_points",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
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
        sa.Column("xp_awarded", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column("teaching_sessions", sa.Column("overall_score", sa.Integer(), nullable=True))
    op.add_column("teaching_sessions", sa.Column("completeness_score", sa.Integer(), nullable=True))
    op.add_column(
        "teaching_sessions", sa.Column("jargon_simplicity_score", sa.Integer(), nullable=True)
    )
    op.add_column("teaching_sessions", sa.Column("clarity_score", sa.Integer(), nullable=True))
    op.add_column("teaching_sessions", sa.Column("accuracy_score", sa.Integer(), nullable=True))

    # 2. Revert Rubrics
    op.drop_column("rubrics", "topic_hooks")

    # 1. Recreate user_profiles table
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
