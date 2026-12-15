import logging
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.integrations.ai.groq_client import GroqClient
from app.modules.knowledge_graph.domain import ConceptNodeStatus, determine_node_status
from app.modules.knowledge_graph.repository import KnowledgeGraphRepository
from app.modules.knowledge_graph.schemas import (
    ConceptEdgeResponse,
    ConceptNodeDetailResponse,
    ConceptNodeResponse,
    GraphStatsResponse,
    KnowledgeGraphResponse,
)
from app.modules.sessions.public import get_vault_telemetry_for_owner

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
        edge_counts = await self.repository.count_edges_by_node_for_owner(owner_subject)

        stats_data = await self.repository.get_graph_stats(owner_subject)
        vault_telemetry = await get_vault_telemetry_for_owner(self.session, owner_subject)

        nodes_response = [
            ConceptNodeResponse(
                id=n.id,
                source_id=n.source_id,
                last_session_id=n.last_session_id,
                concept_name=n.concept_name,
                domain=n.domain,
                status=n.status,  # type: ignore[arg-type]
                summary=n.summary,
                verified_pillar_indices=list(n.verified_pillar_indices or []),
                total_pillars=n.total_pillars,
                edge_count=edge_counts.get(n.id, 0),
                created_at=n.created_at,
                updated_at=n.updated_at,
            )
            for n in nodes
        ]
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
            vault_telemetry=vault_telemetry,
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
            verified_pillar_indices=list(node.verified_pillar_indices or []),
            total_pillars=node.total_pillars,
            edge_count=len(edges_response),
            created_at=node.created_at,
            updated_at=node.updated_at,
            edges=edges_response,
        )

    async def list_grounded_catalog(
        self,
        owner_subject: str,
        *,
        exclude_source_id: UUID | None = None,
        limit: int = 150,
    ) -> list[dict[str, Any]]:
        nodes = await self.repository.list_grounded_catalog(
            owner_subject,
            exclude_source_id=exclude_source_id,
            limit=limit,
        )
        return [
            {
                "id": str(n.id),
                "concept_name": n.concept_name,
                "domain": n.domain,
                "summary": n.summary,
            }
            for n in nodes
        ]

    async def get_graph_counts(self, owner_subject: str) -> dict[str, int]:
        return await self.repository.get_graph_stats(owner_subject)

    async def get_node_verification_progress(
        self,
        owner_subject: str,
        source_id: UUID,
        core_concepts: list[str] | None = None,
    ) -> tuple[list[int], int, list[str], bool, str | None]:
        existing = await self.repository.get_node_by_source(source_id, owner_subject)
        if existing is None:
            return ([], len(core_concepts or []), [], False, None)
        indices = [int(i) for i in (existing.verified_pillar_indices or [])]
        total = existing.total_pillars or len(core_concepts or [])
        is_grounded = existing.status in ("grounded", "synthesized")
        verified_names: list[str] = []
        if core_concepts:
            verified_names = [core_concepts[i] for i in indices if 0 <= i < len(core_concepts)]
        return (indices, total, verified_names, is_grounded, existing.status)

    async def record_session_evaluation(
        self,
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
        existing = await self.repository.get_node_by_source(source_id, owner_subject)
        existing_status = existing.status if existing else None
        prior_indices: set[int] = (
            {int(i) for i in (existing.verified_pillar_indices or [])} if existing else set()
        )
        new_indices: set[int] = {int(i) for i in verified_pillar_indices}
        if existing_status in ("grounded", "synthesized"):
            merged_indices: list[int] = sorted(prior_indices | new_indices)
        else:
            merged_indices = sorted(new_indices)
        effective_total = (
            existing.total_pillars if (existing and existing.total_pillars > 0) else total_pillars
        )
        existing_edge_count = (
            await self.repository.count_edges_for_node(existing.id, owner_subject)
            if existing is not None
            else 0
        )

        provisional_status = determine_node_status(
            verified_pillar_indices=merged_indices,
            total_pillars=effective_total,
            misconception_caught=misconception_caught,
            unresolved_jargon=unresolved_jargon,
            stress_test_passed=stress_test_passed,
            existing_status=existing_status,
            has_synthesized_bridge=existing_edge_count > 0,
        )

        if provisional_status in ("grounded", "synthesized"):
            catalog_nodes = await self.repository.list_grounded_catalog(
                owner_subject=owner_subject,
                exclude_source_id=source_id,
                limit=150,
            )
            catalog_payloads = [
                {
                    "id": str(c.id),
                    "concept_name": c.concept_name,
                    "domain": c.domain,
                    "summary": c.summary,
                }
                for c in catalog_nodes
            ]
            catalog_by_id = {c["id"]: c for c in catalog_payloads}

            # Close read transaction before external Groq calls
            if self.session.in_transaction():
                await self.session.commit()

            try:
                selected_candidates = await groq_client.select_relevant_prior_nodes(
                    new_title=concept_name,
                    new_domain=domain,
                    new_context=debrief_summary,
                    catalog_nodes=catalog_payloads,
                    max_results=3,
                )
            except Exception as err:
                logger.warning("Catalog selector failed, continuing without candidates: %s", err)
                selected_candidates = []

            # Always include explicitly bridged referenced_prior_node_ids in candidate pool
            candidate_by_id: dict[str, dict[str, Any]] = {c["id"]: c for c in selected_candidates}
            valid_ref_ids: list[str] = []
            for rid in referenced_prior_node_ids:
                if rid in catalog_by_id:
                    valid_ref_ids.append(rid)
                    if rid not in candidate_by_id:
                        candidate_by_id[rid] = catalog_by_id[rid]
            candidate_payloads = list(candidate_by_id.values())

            try:
                synthesis = await groq_client.synthesize_graph_connections(
                    new_concept_title=concept_name,
                    new_concept_domain=domain,
                    debrief_summary=debrief_summary,
                    verified_points=verified_points,
                    candidate_past_nodes=candidate_payloads,
                )
                node_summary = synthesis.node_summary
                edge_drafts = synthesis.edges
            except Exception as err:
                logger.warning("Groq synthesis failed, using fallback summary: %s", err)
                node_summary = (
                    debrief_summary.strip() or f"{concept_name} core causal mechanisms grounded."
                )
                edge_drafts = []

            has_synthesized_bridge = (
                existing_edge_count > 0 or len(edge_drafts) > 0 or len(valid_ref_ids) > 0
            )
            final_status = determine_node_status(
                verified_pillar_indices=merged_indices,
                total_pillars=effective_total,
                misconception_caught=misconception_caught,
                unresolved_jargon=unresolved_jargon,
                stress_test_passed=stress_test_passed,
                existing_status=existing_status,
                has_synthesized_bridge=has_synthesized_bridge,
            )

            try:
                async with self.session.begin_nested():
                    new_node = await self.repository.upsert_node(
                        owner_subject=owner_subject,
                        source_id=source_id,
                        last_session_id=session_id,
                        concept_name=concept_name,
                        domain=domain,
                        status=final_status,
                        summary=node_summary,
                        verified_pillar_indices=merged_indices,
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
                    status=final_status,
                    summary=node_summary,
                    verified_pillar_indices=merged_indices,
                    total_pillars=effective_total,
                )
                await self.session.flush()

            created_target_ids: set[str] = set()
            for draft in edge_drafts:
                if draft.target_node_id in catalog_by_id:
                    target_uuid = UUID(draft.target_node_id)
                    await self.repository.upsert_edge(
                        owner_subject=owner_subject,
                        source_node_id=new_node.id,
                        target_node_id=target_uuid,
                        relation_type=draft.relation_type,
                        explanation=draft.explanation,
                        weight=draft.weight,
                    )
                    created_target_ids.add(draft.target_node_id)

            # Retroactive Synthesized Promotion for coherently bridged prior nodes
            for rid in valid_ref_ids:
                if rid not in created_target_ids:
                    await self.repository.upsert_edge(
                        owner_subject=owner_subject,
                        source_node_id=new_node.id,
                        target_node_id=UUID(rid),
                        relation_type="analogous_structure",
                        explanation=f"Teacher coherently bridged {concept_name} with this concept during verification.",
                        weight=0.85,
                    )
            if valid_ref_ids:
                await self.repository.promote_nodes_to_synthesized(
                    owner_subject=owner_subject,
                    node_ids=[UUID(rid) for rid in valid_ref_ids],
                )

            return final_status

        summary_text = (
            debrief_summary.strip()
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
                    status=provisional_status,
                    summary=summary_text,
                    verified_pillar_indices=merged_indices,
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
                status=provisional_status,
                summary=summary_text,
                verified_pillar_indices=merged_indices,
                total_pillars=effective_total,
            )
            await self.session.flush()

        return provisional_status
