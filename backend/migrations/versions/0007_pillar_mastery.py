"""Add pillar mastery tracking to teaching_sessions and concept_nodes."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0007_pillar_mastery"
down_revision: str | None = "0006_knowledge_graph"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "covered_pillar_indices",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "total_pillars",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )
    op.add_column(
        "teaching_sessions",
        sa.Column(
            "pillar_verdicts",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "concept_nodes",
        sa.Column(
            "mastered_pillar_indices",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "concept_nodes",
        sa.Column(
            "total_pillars",
            sa.Integer(),
            nullable=False,
            server_default=sa.text("0"),
        ),
    )


def downgrade() -> None:
    op.drop_column("concept_nodes", "total_pillars")
    op.drop_column("concept_nodes", "mastered_pillar_indices")
    op.drop_column("teaching_sessions", "pillar_verdicts")
    op.drop_column("teaching_sessions", "total_pillars")
    op.drop_column("teaching_sessions", "covered_pillar_indices")
