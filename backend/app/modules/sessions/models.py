from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    DateTime,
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


def _utc_now() -> datetime:
    return datetime.now(UTC)


class TeachingSession(Base):
    __tablename__ = "teaching_sessions"
    __table_args__ = (
        Index("ix_teaching_sessions_owner_subject_created_at", "owner_subject", "created_at"),
        Index("ix_teaching_sessions_source_id", "source_id"),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    owner_subject: Mapped[str] = mapped_column(String(255), nullable=False)
    source_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("sources.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="active",
        server_default=func.text("'active'"),
    )
    comprehension_stage: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="confused",
        server_default=func.text("'confused'"),
    )
    covered_pillar_indices: Mapped[list[int]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    total_pillars: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=func.text("0")
    )
    pillar_verdicts: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    pillar_states: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=func.text("'{}'::jsonb")
    )
    misconception_caught: Mapped[str | None] = mapped_column(Text, nullable=True)
    unresolved_jargon: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    stress_test_passed: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=func.false()
    )
    ready_to_verify: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=func.false()
    )
    matched_prior_nodes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    referenced_prior_node_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    feedback_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    node_status: Mapped[str | None] = mapped_column(String(50), nullable=True)
    evaluating_started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    evaluated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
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

    @property
    def covered_pillars_count(self) -> int:
        return len(self.covered_pillar_indices or [])

    turns: Mapped[list["SessionTurn"]] = relationship(
        "SessionTurn",
        back_populates="session",
        lazy="raise",
        cascade="all, delete-orphan",
        order_by="SessionTurn.turn_order",
    )


class SessionTurn(Base):
    __tablename__ = "session_turns"
    __table_args__ = (
        Index("ix_session_turns_session_id_turn_order", "session_id", "turn_order"),
        UniqueConstraint(
            "session_id",
            "turn_order",
            name="uq_session_turns_session_id_turn_order",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    session_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("teaching_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(50), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    flagged_jargon: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=func.text("'[]'::jsonb"),
    )
    input_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="text",
        server_default=func.text("'text'"),
    )
    turn_order: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
    )

    session: Mapped["TeachingSession"] = relationship(
        "TeachingSession",
        back_populates="turns",
        lazy="raise",
    )
