from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


class Source(Base):
    __tablename__ = "sources"
    __table_args__ = (
        Index("ix_sources_owner_subject_created_at", "owner_subject", "created_at"),
        Index("ix_sources_is_curated_domain", "is_curated", "domain"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    owner_subject: Mapped[str | None] = mapped_column(String(255), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    domain: Mapped[str] = mapped_column(String(50), nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, nullable=False)
    is_curated: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=func.false()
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

    rubric: Mapped["Rubric | None"] = relationship(
        "Rubric",
        back_populates="source",
        uselist=False,
        lazy="raise",
        cascade="all, delete-orphan",
    )


class Rubric(Base):
    __tablename__ = "rubrics"
    __table_args__ = (Index("ix_rubrics_source_id", "source_id", unique=True),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    source_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    core_concepts: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    topic_hooks: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    causal_claims: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    target_jargon: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
    common_misconceptions: Mapped[list[Any]] = mapped_column(JSONB, nullable=False)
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

    source: Mapped["Source"] = relationship(
        "Source",
        back_populates="rubric",
        lazy="raise",
    )
