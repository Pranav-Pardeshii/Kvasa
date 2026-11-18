import logging
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.modules.knowledge_graph.domain import (
    compute_semantic_embedding,
    cosine_similarity,
    determine_node_status,
)
from app.modules.knowledge_graph.repository import KnowledgeGraphRepository
from app.modules.knowledge_graph.schemas import (
    ConceptEdgeResponse,
    ConceptNodeDetailResponse,
    ConceptNodeResponse,
    GraphStatsResponse,
    KnowledgeGraphResponse,
)
from app.modules.sessions.public import get_user_profile_for_owner

logger = logging.getLogger(__name__)


class KnowledgeGraphService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = KnowledgeGraphRepository(session)

    async def get_knowledge_graph(
        self,
        owner_subject: str,
        status_filter: str | None = None,
        domain_filter: str | None = None,
    ) -> KnowledgeGraphResponse:
        nodes = await self.repository.list_nodes_for_owner(
            owner_subject=owner_subject,
            status=status_filter,
            domain=domain_filter,
        )

        allowed_ids = {n.id for n in nodes} if (status_filter or domain_filter) else None
        edges_with_names = await self.repository.list_edges_with_names(
            owner_subject=owner_subject,
            allowed_node_ids=allowed_ids,
        )

        stats_data = await self.repository.get_graph_stats(owner_subject)
        user_profile = await get_user_profile_for_owner(self.session, owner_subject)

        nodes_response = [ConceptNodeResponse.model_validate(n) for n in nodes]
        edges_response = [
            ConceptEdgeResponse(
                id=edge.id,
                source_node_id=edge.source_node_id,
                target_node_id=edge.target_node_id,
                source_concept_name=s_name,
                target_concept_name=t_name,
                relation_type=edge.relation_type,
                explanation=edge.explanation,
                weight=edge.weight,
                created_at=edge.created_at,
            )
            for edge, s_name, t_name in edges_with_names
        ]

        return KnowledgeGraphResponse(
            nodes=nodes_response,
            edges=edges_response,
            stats=GraphStatsResponse(**stats_data),
            user_profile=user_profile,
        )

    async def get_node_detail(self, owner_subject: str, node_id: UUID) -> ConceptNodeDetailResponse:
        node = await self.repository.get_node_by_id(node_id, owner_subject)
        if node is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Concept node was not found.",
            )

        edges_with_names = await self.repository.get_edges_for_node(node_id, owner_subject)
        edges_response = [
            ConceptEdgeResponse(
                id=edge.id,
                source_node_id=edge.source_node_id,
                target_node_id=edge.target_node_id,
                source_concept_name=s_name,
                target_concept_name=t_name,
                relation_type=edge.relation_type,
                explanation=edge.explanation,
                weight=edge.weight,
                created_at=edge.created_at,
            )
            for edge, s_name, t_name in edges_with_names
        ]

        return ConceptNodeDetailResponse(
            id=node.id,
            source_id=node.source_id,
            last_session_id=node.last_session_id,
            concept_name=node.concept_name,
            domain=node.domain,
            status=node.status,  # type: ignore[arg-type]
            summary=node.summary,
            mastery_score=node.mastery_score,
            created_at=node.created_at,
            updated_at=node.updated_at,
            edges=edges_response,
        )

    async def list_mastered_concept_names(self, owner_subject: str, limit: int = 5) -> list[str]:
        return await self.repository.list_mastered_concept_names(owner_subject, limit=limit)

    async def get_node_mastery_progress(
        self,
        owner_subject: str,
        source_id: UUID,
        core_concepts: list[str] | None = None,
    ) -> tuple[list[int], int, list[str], bool]:
        existing = await self.repository.get_node_by_source(source_id, owner_subject)
        if existing is None:
            return ([], len(core_concepts or []), [], False)
        indices = [int(i) for i in (existing.mastered_pillar_indices or [])]
        total = existing.total_pillars or len(core_concepts or [])
        is_mastered = existing.status == "mastered"
        mastered_names: list[str] = []
        if core_concepts:
            mastered_names = [core_concepts[i] for i in indices if 0 <= i < len(core_concepts)]
        return (indices, total, mastered_names, is_mastered)

    async def record_session_evaluation(
        self,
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
        text_for_embedding = f"{concept_name} {' '.join(covered_points)} {feedback_summary}"
        new_embedding = compute_semantic_embedding(text_for_embedding, domain=domain)

        existing = await self.repository.get_node_by_source(source_id, owner_subject)
        existing_status = existing.status if existing else None
        prior_indices: set[int] = (
            {int(i) for i in (existing.mastered_pillar_indices or [])} if existing else set()
        )
        new_indices: set[int] = {int(i) for i in (mastered_pillar_indices or [])}
        merged_indices: list[int] = sorted(list(prior_indices | new_indices))
        effective_total = (
            existing.total_pillars if (existing and existing.total_pillars > 0) else total_pillars
        )

        node_status = determine_node_status(
            overall_score=overall_score,
            accuracy_score=accuracy_score,
            mastered_pillars_count=len(merged_indices),
            total_pillars=effective_total,
            existing_status=existing_status,
        )

        if node_status == "mastered":
            candidate_nodes = await self.repository.list_candidate_nodes(
                owner_subject=owner_subject,
                exclude_source_id=source_id,
            )

            # Compute similarity against all candidate nodes
            ranked_candidates: list[tuple[float, Any]] = []
            for cand in candidate_nodes:
                cand_vec = [float(x) for x in cand.embedding]
                sim = cosine_similarity(new_embedding, cand_vec)
                if sim >= 0.15:
                    ranked_candidates.append((sim, cand))

            ranked_candidates.sort(key=lambda x: x[0], reverse=True)
            top_candidates = [c for _, c in ranked_candidates[:3]]

            candidate_payloads = [
                {
                    "id": str(c.id),
                    "concept_name": c.concept_name,
                    "domain": c.domain,
                    "summary": c.summary,
                }
                for c in top_candidates
            ]

            # Close read transaction before external Groq call
            if self.session.in_transaction():
                await self.session.commit()

            try:
                synthesis = await groq_client.synthesize_graph_connections(
                    new_concept_title=concept_name,
                    new_concept_domain=domain,
                    feedback_summary=feedback_summary,
                    covered_points=covered_points,
                    candidate_past_nodes=candidate_payloads,
                )
                node_summary = synthesis.node_summary
                edge_drafts = synthesis.edges
            except Exception as err:
                logger.warning("Groq synthesis failed, using fallback summary: %s", err)
                node_summary = (
                    feedback_summary.strip() or f"{concept_name} core causal mechanisms mastered."
                )
                edge_drafts = []

            try:
                async with self.session.begin_nested():
                    new_node = await self.repository.upsert_node(
                        owner_subject=owner_subject,
                        source_id=source_id,
                        last_session_id=session_id,
                        concept_name=concept_name,
                        domain=domain,
                        status="mastered",
                        summary=node_summary,
                        mastery_score=overall_score,
                        embedding=new_embedding,
                        mastered_pillar_indices=merged_indices,
                        total_pillars=effective_total,
                    )
                    await self.session.flush()
            except IntegrityError:
                new_node = await self.repository.upsert_node(
                    owner_subject=owner_subject,
                    source_id=source_id,
                    last_session_id=session_id,
                    concept_name=concept_name,
                    domain=domain,
                    status="mastered",
                    summary=node_summary,
                    mastery_score=overall_score,
                    embedding=new_embedding,
                    mastered_pillar_indices=merged_indices,
                    total_pillars=effective_total,
                )
                await self.session.flush()

            # Create edges for matched candidate nodes
            candidate_id_map = {str(c.id): c.id for c in top_candidates}
            for draft in edge_drafts:
                if draft.target_node_id in candidate_id_map:
                    target_uuid = candidate_id_map[draft.target_node_id]
                    await self.repository.upsert_edge(
                        owner_subject=owner_subject,
                        source_node_id=new_node.id,
                        target_node_id=target_uuid,
                        relation_type=draft.relation_type,
                        explanation=draft.explanation,
                        weight=draft.weight,
                    )
        else:
            summary_text = (
                feedback_summary.strip()
                or f"{concept_name} explanation needs further causal refinement."
            )
            try:
                async with self.session.begin_nested():
                    await self.repository.upsert_node(
                        owner_subject=owner_subject,
                        source_id=source_id,
                        last_session_id=session_id,
                        concept_name=concept_name,
                        domain=domain,
                        status=node_status,
                        summary=summary_text,
                        mastery_score=overall_score,
                        embedding=new_embedding,
                        mastered_pillar_indices=merged_indices,
                        total_pillars=effective_total,
                    )
                    await self.session.flush()
            except IntegrityError:
                await self.repository.upsert_node(
                    owner_subject=owner_subject,
                    source_id=source_id,
                    last_session_id=session_id,
                    concept_name=concept_name,
                    domain=domain,
                    status=node_status,
                    summary=summary_text,
                    mastery_score=overall_score,
                    embedding=new_embedding,
                    mastered_pillar_indices=merged_indices,
                    total_pillars=effective_total,
                )
                await self.session.flush()

        return await self.repository.count_mastered_concepts(owner_subject)
