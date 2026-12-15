from typing import Literal

from pydantic import BaseModel, Field

ComprehensionStage = Literal[
    "confused",
    "grasping_basics",
    "probing_mechanisms",
    "ready_for_evaluation",
]

PillarStateValue = Literal["solid", "shaky", "untouched", "previously_verified"]

DirectorDirective = Literal[
    "CALL_OUT_JARGON",
    "PROBE_MECHANISM_GAP",
    "ASK_COUNTERFACTUAL",
    "ASK_CROSS_CONCEPT_ANALOGY",
    "NUDGE_MISSING_SCOPE",
    "PARK_STALLED_AND_MOVE_ON",
    "WRAP_UP_FOR_VERIFICATION",
]


class RubricPayload(BaseModel):
    core_concepts: list[str] = Field(default_factory=list)
    topic_hooks: list[str] = Field(default_factory=list)
    causal_claims: list[str] = Field(default_factory=list)
    target_jargon: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)


class DirectorTurnPayload(BaseModel):
    pillar_evidence: dict[str, str] = Field(default_factory=dict)
    pillar_states: dict[str, PillarStateValue] = Field(default_factory=dict)
    flagged_jargon: list[str] = Field(default_factory=list)
    suspected_misconception: str | None = None
    stress_test_passed: bool = False
    stalled_on_pillar: bool = False
    next_directive: DirectorDirective = "PROBE_MECHANISM_GAP"
    target_pillar_index: int | None = None
    target_topic_hook: str | None = None
    referenced_prior_node_id: str | None = None


class StudentTurnPayload(BaseModel):
    reply: str
    flagged_jargon: list[str] = Field(default_factory=list)
    comprehension_stage: ComprehensionStage = "confused"


class PillarVerdict(BaseModel):
    pillar_index: int
    pillar_name: str
    status: PillarStateValue
    evidence_quote: str | None = None
    gap_note: str = ""


class JudgeEvaluationPayload(BaseModel):
    pillar_verdicts: list[PillarVerdict] = Field(default_factory=list[PillarVerdict])
    misconception_caught: str | None = None
    unresolved_jargon: list[str] = Field(default_factory=list[str])
    stress_test_passed: bool = False
    debrief_summary: str
    referenced_prior_node_ids: list[str] = Field(default_factory=list[str])


class ConceptEdgeDraft(BaseModel):
    target_node_id: str
    relation_type: str
    explanation: str
    weight: float = 0.75


class GraphSynthesisPayload(BaseModel):
    node_summary: str
    edges: list[ConceptEdgeDraft] = Field(default_factory=list[ConceptEdgeDraft])


class CatalogSelectionPayload(BaseModel):
    selected_node_ids: list[str] = Field(default_factory=list[str])


__all__ = [
    "CatalogSelectionPayload",
    "ComprehensionStage",
    "ConceptEdgeDraft",
    "DirectorDirective",
    "DirectorTurnPayload",
    "GraphSynthesisPayload",
    "JudgeEvaluationPayload",
    "PillarStateValue",
    "PillarVerdict",
    "RubricPayload",
    "StudentTurnPayload",
]
