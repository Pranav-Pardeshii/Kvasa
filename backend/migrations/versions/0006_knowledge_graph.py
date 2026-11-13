"""Create concept_nodes and concept_edges tables for Personal Knowledge Graph."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0006_knowledge_graph"
down_revision: str | None = "0005_eval_user_profiles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "concept_nodes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=False),
        sa.Column("source_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("last_session_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column("concept_name", sa.String(length=255), nullable=False),
        sa.Column("domain", sa.String(length=50), nullable=False),
        sa.Column(
            "status",
            sa.String(length=50),
            nullable=False,
            server_default=sa.text("'partial'"),
        ),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("mastery_score", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column(
            "embedding",
            JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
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
        sa.ForeignKeyConstraint(
            ["last_session_id"],
            ["teaching_sessions.id"],
            name=op.f("fk_concept_nodes_last_session_id_teaching_sessions"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_id"],
            ["sources.id"],
            name=op.f("fk_concept_nodes_source_id_sources"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_concept_nodes")),
        sa.UniqueConstraint(
            "owner_subject", "source_id", name=op.f("uq_concept_nodes_owner_source")
        ),
    )
    op.create_index(
        "ix_concept_nodes_owner_subject_domain",
        "concept_nodes",
        ["owner_subject", "domain"],
        unique=False,
    )
    op.create_index(
        "ix_concept_nodes_owner_subject_status",
        "concept_nodes",
        ["owner_subject", "status"],
        unique=False,
    )

    op.create_table(
        "concept_edges",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("owner_subject", sa.String(length=255), nullable=False),
        sa.Column("source_node_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("target_node_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("relation_type", sa.String(length=100), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False, server_default=sa.text("0.75")),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.ForeignKeyConstraint(
            ["source_node_id"],
            ["concept_nodes.id"],
            name=op.f("fk_concept_edges_source_node_id_concept_nodes"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["target_node_id"],
            ["concept_nodes.id"],
            name=op.f("fk_concept_edges_target_node_id_concept_nodes"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_concept_edges")),
    )
    op.create_index(
        "ix_concept_edges_owner_subject",
        "concept_edges",
        ["owner_subject"],
        unique=False,
    )
    op.create_index(
        "ix_concept_edges_source_target",
        "concept_edges",
        ["source_node_id", "target_node_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_concept_edges_source_target", table_name="concept_edges")
    op.drop_index("ix_concept_edges_owner_subject", table_name="concept_edges")
    op.drop_table("concept_edges")

    op.drop_index("ix_concept_nodes_owner_subject_status", table_name="concept_nodes")
    op.drop_index("ix_concept_nodes_owner_subject_domain", table_name="concept_nodes")
    op.drop_table("concept_nodes")
