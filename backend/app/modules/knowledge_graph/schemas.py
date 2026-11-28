from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.modules.sessions.public import VaultTelemetryResponse

ConceptNodeStatus = Literal["misaligned", "forming", "grounded", "synthesized"]
DomainType = Literal["tech", "science", "psychology", "economics", "philosophy"]


class ConceptNodeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_id: UUID | None = None
    last_session_id: UUID | None = None
    concept_name: str
    domain: str
    status: ConceptNodeStatus
    summary: str
    verified_pillar_indices: list[int] = Field(default_factory=list[int])
    total_pillars: int = 0
    edge_count: int = 0
    created_at: datetime
    updated_at: datetime


class ConceptEdgeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_node_id: UUID
    target_node_id: UUID
    source_concept_name: str
    target_concept_name: str
    relation_type: str
    explanation: str
    weight: float
    created_at: datetime


class GraphStatsResponse(BaseModel):
    total_nodes: int
    synthesized_count: int
    grounded_count: int
    forming_count: int
    misaligned_count: int
    total_edges: int


class KnowledgeGraphResponse(BaseModel):
    nodes: list[ConceptNodeResponse]
    edges: list[ConceptEdgeResponse]
    stats: GraphStatsResponse
    vault_telemetry: VaultTelemetryResponse


class ConceptNodeDetailResponse(ConceptNodeResponse):
    edges: list[ConceptEdgeResponse] = Field(default_factory=list[ConceptEdgeResponse])


__all__ = [
    "ConceptEdgeResponse",
    "ConceptNodeDetailResponse",
    "ConceptNodeResponse",
    "ConceptNodeStatus",
    "DomainType",
    "GraphStatsResponse",
    "KnowledgeGraphResponse",
]
