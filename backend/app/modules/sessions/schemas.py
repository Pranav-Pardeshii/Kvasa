from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.modules.sources.schemas import OffsetPagination

ComprehensionStageType = Literal[
    "confused",
    "grasping_basics",
    "probing_mechanisms",
    "ready_for_evaluation",
]


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: UUID


class SessionTurnCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str = Field(min_length=1, max_length=10000)

    @field_validator("content")
    @classmethod
    def validate_content(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Turn content cannot be blank.")
        return stripped


class SessionTurnResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    role: str
    content: str
    flagged_jargon: list[str] = Field(default_factory=list)
    input_mode: str = "text"
    turn_order: int
    created_at: datetime


class PillarVerdictResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pillar_index: int
    pillar_name: str
    status: Literal["mastered", "partial", "missed"]
    reason: str


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    source_title: str = ""
    domain: str = "tech"
    status: str
    comprehension_stage: str
    overall_score: int | None = None
    xp_awarded: int = 0
    covered_pillars_count: int = 0
    total_pillars: int = 0
    created_at: datetime
    updated_at: datetime


class SessionDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    source_title: str
    domain: str
    status: str
    comprehension_stage: str
    turns: list[SessionTurnResponse] = Field(default_factory=list[SessionTurnResponse])
    overall_score: int | None = None
    accuracy_score: int | None = None
    clarity_score: int | None = None
    jargon_simplicity_score: int | None = None
    completeness_score: int | None = None
    covered_points: list[str] = Field(default_factory=list)
    missed_points: list[str] = Field(default_factory=list)
    feedback_summary: str | None = None
    xp_awarded: int = 0
    covered_pillars_count: int = 0
    total_pillars: int = 0
    pillar_verdicts: list[PillarVerdictResponse] = Field(
        default_factory=list[PillarVerdictResponse]
    )
    evaluated_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


class SessionListResponse(BaseModel):
    items: list[SessionResponse]
    pagination: OffsetPagination


class TurnExchangeResponse(BaseModel):
    user_turn: SessionTurnResponse
    student_turn: SessionTurnResponse
    comprehension_stage: str
    covered_pillars_count: int = 0
    total_pillars: int = 0


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    owner_subject: str
    xp: int
    student_level: int
    streak_days: int
    sessions_completed: int
    concepts_mastered: int
    xp_to_next_level: int


class SessionEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    source_id: UUID
    status: str
    mastered: bool
    accuracy_score: int
    clarity_score: int
    jargon_simplicity_score: int
    completeness_score: int
    overall_score: int
    covered_points: list[str]
    missed_points: list[str]
    feedback_summary: str
    xp_awarded: int
    evaluated_at: datetime
    covered_pillars_count: int = 0
    total_pillars: int = 0
    newly_mastered_pillars_count: int = 0
    pillar_verdicts: list[PillarVerdictResponse] = Field(
        default_factory=list[PillarVerdictResponse]
    )
    user_profile: UserProfileResponse


__all__ = [
    "ComprehensionStageType",
    "PillarVerdictResponse",
    "SessionCreate",
    "SessionDetailResponse",
    "SessionEvaluationResponse",
    "SessionListResponse",
    "SessionResponse",
    "SessionTurnCreate",
    "SessionTurnResponse",
    "TurnExchangeResponse",
    "UserProfileResponse",
]
