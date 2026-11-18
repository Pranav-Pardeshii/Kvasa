"""Public cross-module interface for the Knowledge Graph module."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.integrations.ai.groq_client import GroqClient


@dataclass(frozen=True)
class NodeMasteryProgress:
    mastered_pillar_indices: list[int]
    total_pillars: int
    mastered_pillar_names: list[str]
    is_mastered: bool


async def list_mastered_concepts_for_owner(
    session: AsyncSession,
    owner_subject: str,
    limit: int = 5,
) -> list[str]:
    """Retrieve concept names of previously mastered nodes for student grounding."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    return await KnowledgeGraphService(session).list_mastered_concept_names(
        owner_subject, limit=limit
    )


async def get_node_mastery_progress(
    session: AsyncSession,
    owner_subject: str,
    source_id: UUID,
    core_concepts: list[str] | None = None,
) -> NodeMasteryProgress:
    """Retrieve concept node mastery state, covered pillars, and names."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    res = await KnowledgeGraphService(session).get_node_mastery_progress(
        owner_subject=owner_subject,
        source_id=source_id,
        core_concepts=core_concepts,
    )
    return NodeMasteryProgress(
        mastered_pillar_indices=res[0],
        total_pillars=res[1],
        mastered_pillar_names=res[2],
        is_mastered=res[3],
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
    overall_score: int,
    accuracy_score: int,
    covered_points: list[str],
    missed_points: list[str],
    feedback_summary: str,
    mastered_pillar_indices: list[int] | None = None,
    total_pillars: int = 0,
) -> int:
    """Record evaluation outcome in personal knowledge graph with semantic synthesis."""
    from app.modules.knowledge_graph.service import KnowledgeGraphService

    return await KnowledgeGraphService(session).record_session_evaluation(
        groq_client=groq_client,
        owner_subject=owner_subject,
        source_id=source_id,
        session_id=session_id,
        concept_name=concept_name,
        domain=domain,
        overall_score=overall_score,
        accuracy_score=accuracy_score,
        covered_points=covered_points,
        missed_points=missed_points,
        feedback_summary=feedback_summary,
        mastered_pillar_indices=mastered_pillar_indices,
        total_pillars=total_pillars,
    )


__all__ = [
    "NodeMasteryProgress",
    "get_node_mastery_progress",
    "list_mastered_concepts_for_owner",
    "record_session_evaluation_in_graph",
]
