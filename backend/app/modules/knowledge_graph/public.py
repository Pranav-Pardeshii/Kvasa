"""Public cross-module interface for the Knowledge Graph module."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.integrations.ai.groq_client import GroqClient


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
    )


__all__ = [
    "list_mastered_concepts_for_owner",
    "record_session_evaluation_in_graph",
]
