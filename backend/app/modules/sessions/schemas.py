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

PillarVerdictStatus = Literal["solid", "shaky", "untouched", "previously_verified"]
NodeEpistemicStatus = Literal["misaligned", "forming", "grounded", "synthesized"]


class SessionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: UUID
    resume_active: bool = False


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
    status: PillarVerdictStatus
    evidence_quote: str | None = None
    gap_note: str = ""


class VaultTelemetryResponse(BaseModel):
    owner_subject: str
    grounded_count: int = 0
    synthesized_count: int = 0
    forming_count: int = 0
    misaligned_count: int = 0
    total_synapses: int = 0
    sessions_completed: int = 0


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    source_title: str = ""
    domain: str = "tech"
    status: str
    comprehension_stage: str
    node_status: NodeEpistemicStatus | None = None
    covered_pillars_count: int = 0
    total_pillars: int = 0
    ready_to_verify: bool = False
    stress_test_passed: bool = False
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
    covered_pillars_count: int = 0
    total_pillars: int = 0
    ready_to_verify: bool = False
    can_continue_in_session: bool = True
    missing_topic_hooks: list[str] = Field(default_factory=list)
    flagged_tension: str | None = None
    user_turn_count: int = 0
    max_user_turns: int = 4
    node_status: NodeEpistemicStatus | None = None
    misconception_caught: str | None = None
    unresolved_jargon: list[str] = Field(default_factory=list)
    stress_test_passed: bool = False
    debrief_summary: str | None = None
    pillar_verdicts: list[PillarVerdictResponse] = Field(
        default_factory=list[PillarVerdictResponse]
    )
    referenced_prior_node_ids: list[str] = Field(default_factory=list)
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
    ready_to_verify: bool = False
    missing_topic_hooks: list[str] = Field(default_factory=list)
    flagged_tension: str | None = None
    can_continue_in_session: bool = True
    user_turn_count: int = 0
    max_user_turns: int = 4
    stress_test_passed: bool = False


class NudgeResponse(BaseModel):
    student_turn: SessionTurnResponse
    ready_to_verify: bool
    missing_topic_hooks: list[str] = Field(default_factory=list)
    flagged_tension: str | None = None
    can_continue_in_session: bool


class SessionEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: UUID
    source_id: UUID
    status: str
    node_status: NodeEpistemicStatus
    grounded: bool
    misconception_caught: str | None = None
    unresolved_jargon: list[str] = Field(default_factory=list)
    stress_test_passed: bool = False
    debrief_summary: str
    evaluated_at: datetime
    covered_pillars_count: int = 0
    total_pillars: int = 0
    newly_verified_pillars_count: int = 0
    pillar_verdicts: list[PillarVerdictResponse] = Field(
        default_factory=list[PillarVerdictResponse]
    )
    referenced_prior_node_ids: list[str] = Field(default_factory=list)
    vault_telemetry: VaultTelemetryResponse


__all__ = [
    "ComprehensionStageType",
    "NodeEpistemicStatus",
    "NudgeResponse",
    "PillarVerdictResponse",
    "PillarVerdictStatus",
    "SessionCreate",
    "SessionDetailResponse",
    "SessionEvaluationResponse",
    "SessionListResponse",
    "SessionResponse",
    "SessionTurnCreate",
    "SessionTurnResponse",
    "TurnExchangeResponse",
    "VaultTelemetryResponse",
]
