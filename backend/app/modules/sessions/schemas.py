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


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID
    status: str
    comprehension_stage: str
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
    created_at: datetime
    updated_at: datetime


class SessionListResponse(BaseModel):
    items: list[SessionResponse]
    pagination: OffsetPagination


class TurnExchangeResponse(BaseModel):
    user_turn: SessionTurnResponse
    student_turn: SessionTurnResponse
    comprehension_stage: str
