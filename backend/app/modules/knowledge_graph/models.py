from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


class ConceptNode(Base):
    __tablename__ = "concept_nodes"
    __table_args__ = (
        Index("ix_concept_nodes_owner_subject_status", "owner_subject", "status"),
        Index("ix_concept_nodes_owner_subject_domain", "owner_subject", "domain"),
        UniqueConstraint("owner_subject", "source_id", name="uq_concept_nodes_owner_source"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    owner_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    source_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sources.id", ondelete="SET NULL"),
        nullable=True,
    )
    last_session_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("teaching_sessions.id", ondelete="SET NULL"),
        nullable=True,
    )
    concept_name: Mapped[str] = mapped_column(String(255), nullable=False)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="partial",
        server_default=func.text("'partial'"),
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    mastery_score: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=func.text("0"),
    )
    mastered_pillar_indices: Mapped[list[int]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=func.text("'[]'::jsonb"),
    )
    total_pillars: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=func.text("0"),
    )
    embedding: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=func.text("'[]'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
        onupdate=_utc_now,
    )


class ConceptEdge(Base):
    __tablename__ = "concept_edges"
    __table_args__ = (
        Index("ix_concept_edges_owner_subject", "owner_subject"),
        Index("ix_concept_edges_source_target", "source_node_id", "target_node_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    owner_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    source_node_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("concept_nodes.id", ondelete="CASCADE"),
        nullable=False,
    )
    target_node_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("concept_nodes.id", ondelete="CASCADE"),
        nullable=False,
    )
    relation_type: Mapped[str] = mapped_column(String(100), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.75)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )


__all__ = ["ConceptNode", "ConceptEdge"]
