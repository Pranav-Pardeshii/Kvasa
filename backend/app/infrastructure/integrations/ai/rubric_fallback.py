from typing import Literal

from pydantic import BaseModel, Field

ComprehensionStage = Literal[
    "confused",
    "grasping_basics",
    "probing_mechanisms",
    "ready_for_evaluation",
]


class RubricPayload(BaseModel):
    core_concepts: list[str] = Field(default_factory=list)
    causal_claims: list[str] = Field(default_factory=list)
    target_jargon: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)


class StudentTurnPayload(BaseModel):
    reply: str
    flagged_jargon: list[str] = Field(default_factory=list)
    comprehension_stage: ComprehensionStage = "confused"


class PillarVerdict(BaseModel):
    pillar_index: int
    pillar_name: str
    status: Literal["mastered", "partial", "missed"]
    reason: str


class PillarProgressPayload(BaseModel):
    covered_indices: list[int] = Field(default_factory=list[int])


class JudgeEvaluationPayload(BaseModel):
    accuracy_score: int
    clarity_score: int
    jargon_simplicity_score: int
    completeness_score: int
    overall_score: int
    covered_points: list[str] = Field(default_factory=list[str])
    missed_points: list[str] = Field(default_factory=list[str])
    feedback_summary: str
    pillar_verdicts: list[PillarVerdict] = Field(default_factory=list[PillarVerdict])


class ConceptEdgeDraft(BaseModel):
    target_node_id: str
    relation_type: str
    explanation: str
    weight: float = 0.75


class GraphSynthesisPayload(BaseModel):
    node_summary: str
    edges: list[ConceptEdgeDraft] = Field(default_factory=list[ConceptEdgeDraft])


__all__ = [
    "ComprehensionStage",
    "ConceptEdgeDraft",
    "GraphSynthesisPayload",
    "JudgeEvaluationPayload",
    "PillarProgressPayload",
    "PillarVerdict",
    "RubricPayload",
    "StudentTurnPayload",
]
