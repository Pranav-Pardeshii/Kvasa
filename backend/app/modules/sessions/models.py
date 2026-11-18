from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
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
    accuracy_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clarity_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    jargon_simplicity_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completeness_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    overall_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    covered_points: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
    )
    missed_points: Mapped[list[Any]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=func.text("'[]'::jsonb")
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
    feedback_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    @property
    def covered_pillars_count(self) -> int:
        return len(self.covered_pillar_indices or [])

    xp_awarded: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=func.text("0")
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

    turns: Mapped[list["SessionTurn"]] = relationship(
        "SessionTurn",
        back_populates="session",
        lazy="raise",
        cascade="all, delete-orphan",
        order_by="SessionTurn.turn_order",
    )


class SessionTurn(Base):
    __tablename__ = "session_turns"
    __table_args__ = (Index("ix_session_turns_session_id_turn_order", "session_id", "turn_order"),)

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


class UserProfile(Base):
    __tablename__ = "user_profiles"
    __table_args__ = (Index("ix_user_profiles_owner_subject", "owner_subject"),)

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid4)
    owner_subject: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    xp: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=func.text("0")
    )
    student_level: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=func.text("1")
    )
    streak_days: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default=func.text("1")
    )
    sessions_completed: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=func.text("0")
    )
    concepts_mastered: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default=func.text("0")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=_utc_now, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_utc_now,
        server_default=func.now(),
        onupdate=_utc_now,
    )
