"""Public cross-module interface for the Knowledge Graph module."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.modules.knowledge_graph.domain import ConceptNodeStatus, determine_node_status


@dataclass(frozen=True)
class NodeVerificationProgress:
    verified_pillar_indices: list[int]
    total_pillars: int
    verified_pillar_names: list[str]
    is_grounded: bool
    status: str | None = None


async def list_grounded_catalog_for_owner(
    session: AsyncSession,
    owner_subject: str,
    *,
    exclude_source_id: UUID | None = None,
    limit: int = 150,
) -> list[dict[str, Any]]:
    """Retrieve grounded/synthesized concept node summaries for semantic catalog selection."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    return await KnowledgeGraphService(session).list_grounded_catalog(
        owner_subject,
        exclude_source_id=exclude_source_id,
        limit=limit,
    )


async def get_graph_counts_for_owner(
    session: AsyncSession,
    owner_subject: str,
) -> dict[str, int]:
    """Retrieve real-time SQL node and edge counts for VaultTelemetry."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    return await KnowledgeGraphService(session).get_graph_counts(owner_subject)


async def get_node_verification_progress(
    session: AsyncSession,
    owner_subject: str,
    source_id: UUID,
    core_concepts: list[str] | None = None,
) -> NodeVerificationProgress:
    """Retrieve concept node verification state, covered pillars, and names."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    res = await KnowledgeGraphService(session).get_node_verification_progress(
        owner_subject=owner_subject,
        source_id=source_id,
        core_concepts=core_concepts,
    )
    return NodeVerificationProgress(
        verified_pillar_indices=res[0],
        total_pillars=res[1],
        verified_pillar_names=res[2],
        is_grounded=res[3],
        status=res[4],
    )


async def record_session_evaluation_in_graph(
    session: AsyncSession,
    groq_client: GroqClient,
    *,
    owner_subject: str,
    source_id: UUID,
    session_id: UUID,
    concept_name: str,
    domain: str,
    verified_pillar_indices: list[int],
    total_pillars: int,
    misconception_caught: str | None,
    unresolved_jargon: list[str],
    stress_test_passed: bool,
    debrief_summary: str,
    verified_points: list[str],
    referenced_prior_node_ids: list[str],
) -> ConceptNodeStatus:
    """Record epistemic evaluation outcome in personal knowledge graph."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    return await KnowledgeGraphService(session).record_session_evaluation(
        groq_client=groq_client,
        owner_subject=owner_subject,
        source_id=source_id,
        session_id=session_id,
        concept_name=concept_name,
        domain=domain,
        verified_pillar_indices=verified_pillar_indices,
        total_pillars=total_pillars,
        misconception_caught=misconception_caught,
        unresolved_jargon=unresolved_jargon,
        stress_test_passed=stress_test_passed,
        debrief_summary=debrief_summary,
        verified_points=verified_points,
        referenced_prior_node_ids=referenced_prior_node_ids,
    )


__all__ = [
    "ConceptNodeStatus",
    "NodeVerificationProgress",
    "determine_node_status",
    "get_graph_counts_for_owner",
    "get_node_verification_progress",
    "list_grounded_catalog_for_owner",
    "record_session_evaluation_in_graph",
]
