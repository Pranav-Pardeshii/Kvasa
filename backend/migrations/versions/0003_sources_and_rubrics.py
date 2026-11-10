"""Create sources and rubrics tables, and drop projects table."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_sources_and_rubrics"
down_revision: str | None = "0002_projects"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Drop reference projects table and its index
    op.drop_index("ix_projects_owner_subject_created_at", table_name="projects")
    op.drop_table("projects")

    # Create sources table
    op.create_table(
        "sources",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("domain", sa.String(length=50), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column(
            "is_curated",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_sources")),
    )
    op.create_index(
        "ix_sources_owner_subject_created_at",
        "sources",
        ["owner_subject", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_sources_is_curated_domain",
        "sources",
        ["is_curated", "domain"],
        unique=False,
    )

    # Create rubrics table
    op.create_table(
        "rubrics",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column(
            "source_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey(
                "sources.id", ondelete="CASCADE", name=op.f("fk_rubrics_source_id_sources")
            ),
            nullable=False,
        ),
        sa.Column(
            "core_concepts",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "causal_claims",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "target_jargon",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column(
            "common_misconceptions",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_rubrics")),
        sa.UniqueConstraint("source_id", name=op.f("uq_rubrics_source_id")),
    )
    op.create_index(
        "ix_rubrics_source_id",
        "rubrics",
        ["source_id"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ix_rubrics_source_id", table_name="rubrics")
    op.drop_table("rubrics")
    op.drop_index("ix_sources_is_curated_domain", table_name="sources")
    op.drop_index("ix_sources_owner_subject_created_at", table_name="sources")
    op.drop_table("sources")

    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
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
        sa.PrimaryKeyConstraint("id", name=op.f("pk_projects")),
    )
    op.create_index(
        "ix_projects_owner_subject_created_at",
        "projects",
        ["owner_subject", "created_at"],
        unique=False,
    )
