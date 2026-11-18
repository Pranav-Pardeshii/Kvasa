from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Uuid, and_, case, func, literal, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import aliased

from app.modules.knowledge_graph.models import ConceptEdge, ConceptNode


class KnowledgeGraphRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_node_by_id(self, node_id: UUID, owner_subject: str) -> ConceptNode | None:
        stmt = select(ConceptNode).where(
            ConceptNode.id == node_id,
            ConceptNode.owner_subject == owner_subject,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_node_by_source(self, source_id: UUID, owner_subject: str) -> ConceptNode | None:
        stmt = select(ConceptNode).where(
            ConceptNode.source_id == source_id,
            ConceptNode.owner_subject == owner_subject,
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_nodes_for_owner(
        self,
        owner_subject: str,
        status: str | None = None,
        domain: str | None = None,
    ) -> list[ConceptNode]:
        stmt = (
            select(ConceptNode)
            .where(ConceptNode.owner_subject == owner_subject)
            .order_by(ConceptNode.created_at.desc())
        )
        if status:
            stmt = stmt.where(ConceptNode.status == status)
        if domain:
            stmt = stmt.where(ConceptNode.domain == domain)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_all_nodes_for_owner(self, owner_subject: str) -> list[ConceptNode]:
        stmt = (
            select(ConceptNode)
            .where(ConceptNode.owner_subject == owner_subject)
            .order_by(ConceptNode.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_mastered_concept_names(self, owner_subject: str, limit: int = 5) -> list[str]:
        stmt = (
            select(ConceptNode.concept_name)
            .where(
                ConceptNode.owner_subject == owner_subject,
                ConceptNode.status == "mastered",
            )
            .order_by(ConceptNode.updated_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def list_candidate_nodes(
        self, owner_subject: str, exclude_source_id: UUID | None = None
    ) -> list[ConceptNode]:
        stmt = select(ConceptNode).where(ConceptNode.owner_subject == owner_subject)
        if exclude_source_id is not None:
            stmt = stmt.where(
                or_(
                    ConceptNode.source_id != exclude_source_id,
                    ConceptNode.source_id.is_(None),
                )
            )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_node(
        self,
        *,
        owner_subject: str,
        source_id: UUID | None,
        last_session_id: UUID | None,
        concept_name: str,
        domain: str,
        status: str,
        summary: str,
        mastery_score: int,
        embedding: list[Any],
        mastered_pillar_indices: list[int] | None = None,
        total_pillars: int = 0,
    ) -> ConceptNode:
        existing: ConceptNode | None = None
        if source_id is not None:
            existing = await self.get_node_by_source(source_id, owner_subject)

        new_indices = [int(i) for i in (mastered_pillar_indices or [])]

        if existing is not None:
            existing.concept_name = concept_name
            existing.domain = domain

            # High-water union of mastered pillar indices
            current_indices = set(existing.mastered_pillar_indices or [])
            merged_indices = sorted(list(current_indices | set(new_indices)))
            existing.mastered_pillar_indices = merged_indices
            if total_pillars > 0:
                existing.total_pillars = total_pillars

            effective_total = existing.total_pillars or total_pillars
            if existing.status == "mastered":
                existing.mastery_score = max(existing.mastery_score, mastery_score)
            elif mastery_score >= 70:
                existing.mastery_score = max(existing.mastery_score, mastery_score)
            elif effective_total > 0:
                pillar_score = round(len(merged_indices) / effective_total * 100)
                existing.mastery_score = max(existing.mastery_score, pillar_score)
            else:
                existing.mastery_score = max(existing.mastery_score, mastery_score)

            if existing.status == "mastered":
                existing.status = "mastered"
                if status == "mastered":
                    existing.summary = summary
                    existing.embedding = embedding
            elif effective_total > 0 and len(merged_indices) >= effective_total:
                existing.status = "mastered"
                existing.summary = summary
                existing.embedding = embedding
            else:
                existing.status = status
                existing.summary = summary
                existing.embedding = embedding

            existing.last_session_id = last_session_id
            existing.updated_at = datetime.now(UTC)
            return existing

        effective_total = total_pillars
        computed_score = mastery_score
        if mastery_score >= 70:
            computed_score = mastery_score
        elif effective_total > 0:
            pillar_score = round(len(new_indices) / effective_total * 100)
            computed_score = max(mastery_score, pillar_score)

        new_node = ConceptNode(
            owner_subject=owner_subject,
            source_id=source_id,
            last_session_id=last_session_id,
            concept_name=concept_name,
            domain=domain,
            status=status,
            summary=summary,
            mastery_score=computed_score,
            embedding=embedding,
            mastered_pillar_indices=new_indices,
            total_pillars=total_pillars,
        )
        self.session.add(new_node)
        return new_node

    async def upsert_edge(
        self,
        *,
        owner_subject: str,
        source_node_id: UUID,
        target_node_id: UUID,
        relation_type: str,
        explanation: str,
        weight: float,
    ) -> ConceptEdge:
        stmt = select(ConceptEdge).where(
            ConceptEdge.owner_subject == owner_subject,
            ConceptEdge.source_node_id == source_node_id,
            ConceptEdge.target_node_id == target_node_id,
        )
        result = await self.session.execute(stmt)
        existing = result.scalar_one_or_none()

        if existing is not None:
            existing.relation_type = relation_type
            existing.explanation = explanation
            existing.weight = weight
            existing.created_at = datetime.now(UTC)
            return existing

        new_edge = ConceptEdge(
            owner_subject=owner_subject,
            source_node_id=source_node_id,
            target_node_id=target_node_id,
            relation_type=relation_type,
            explanation=explanation,
            weight=weight,
        )
        self.session.add(new_edge)
        return new_edge

    async def list_edges_with_names(
        self,
        owner_subject: str,
        allowed_node_ids: set[UUID] | None = None,
    ) -> list[tuple[ConceptEdge, str, str]]:
        source_alias = aliased(ConceptNode)
        target_alias = aliased(ConceptNode)

        stmt = (
            select(
                ConceptEdge,
                source_alias.concept_name,
                target_alias.concept_name,
            )
            .join(source_alias, ConceptEdge.source_node_id == source_alias.id)
            .join(target_alias, ConceptEdge.target_node_id == target_alias.id)
            .where(
                ConceptEdge.owner_subject == owner_subject,
                source_alias.owner_subject == owner_subject,
                target_alias.owner_subject == owner_subject,
            )
        )

        if allowed_node_ids is not None:
            stmt = stmt.where(
                ConceptEdge.source_node_id.in_(allowed_node_ids),
                ConceptEdge.target_node_id.in_(allowed_node_ids),
            )

        stmt = stmt.order_by(ConceptEdge.created_at.desc())
        result = await self.session.execute(stmt)
        rows = result.all()
        return [(row[0], row[1], row[2]) for row in rows]

    async def get_connected_node_ids_cte(
        self,
        root_node_id: UUID,
        owner_subject: str,
        max_depth: int = 2,
    ) -> set[UUID]:
        base_query = select(
            literal(root_node_id, type_=Uuid(as_uuid=True)).label("node_id"),
            literal(0).label("depth"),
        )
        cte = base_query.cte(name="concept_traversal", recursive=True)

        next_node = case(
            (ConceptEdge.source_node_id == cte.c.node_id, ConceptEdge.target_node_id),
            else_=ConceptEdge.source_node_id,
        ).label("node_id")

        recursive_query = (
            select(
                next_node,
                (cte.c.depth + 1).label("depth"),
            )
            .select_from(
                cte.join(
                    ConceptEdge,
                    and_(
                        ConceptEdge.owner_subject == owner_subject,
                        or_(
                            ConceptEdge.source_node_id == cte.c.node_id,
                            ConceptEdge.target_node_id == cte.c.node_id,
                        ),
                    ),
                )
            )
            .where(cte.c.depth < max_depth)
        )

        traversal_cte = cte.union_all(recursive_query)
        stmt = select(traversal_cte.c.node_id).distinct()
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def get_edges_for_node(
        self,
        node_id: UUID,
        owner_subject: str,
        max_depth: int = 1,
    ) -> list[tuple[ConceptEdge, str, str]]:
        connected_ids = await self.get_connected_node_ids_cte(
            node_id, owner_subject, max_depth=max_depth
        )
        if not connected_ids:
            return []

        source_alias = aliased(ConceptNode)
        target_alias = aliased(ConceptNode)

        where_clauses = [
            ConceptEdge.owner_subject == owner_subject,
            ConceptEdge.source_node_id.in_(connected_ids),
            ConceptEdge.target_node_id.in_(connected_ids),
        ]
        if max_depth <= 1:
            where_clauses.append(
                or_(
                    ConceptEdge.source_node_id == node_id,
                    ConceptEdge.target_node_id == node_id,
                )
            )

        stmt = (
            select(
                ConceptEdge,
                source_alias.concept_name,
                target_alias.concept_name,
            )
            .join(source_alias, ConceptEdge.source_node_id == source_alias.id)
            .join(target_alias, ConceptEdge.target_node_id == target_alias.id)
            .where(*where_clauses)
            .order_by(ConceptEdge.created_at.desc())
        )
        result = await self.session.execute(stmt)
        rows = result.all()
        return [(row[0], row[1], row[2]) for row in rows]

    async def count_mastered_concepts(self, owner_subject: str) -> int:
        stmt = select(func.count(ConceptNode.id)).where(
            ConceptNode.owner_subject == owner_subject,
            ConceptNode.status == "mastered",
        )
        result = await self.session.execute(stmt)
        return int(result.scalar_one() or 0)

    async def get_graph_stats(self, owner_subject: str) -> dict[str, int]:
        nodes_stmt = (
            select(ConceptNode.status, func.count(ConceptNode.id))
            .where(ConceptNode.owner_subject == owner_subject)
            .group_by(ConceptNode.status)
        )
        result = await self.session.execute(nodes_stmt)
        counts = dict(result.all())

        edges_stmt = select(func.count(ConceptEdge.id)).where(
            ConceptEdge.owner_subject == owner_subject
        )
        edges_res = await self.session.execute(edges_stmt)
        total_edges = edges_res.scalar_one() or 0

        mastered = counts.get("mastered", 0)
        partial = counts.get("partial", 0)
        misconception = counts.get("misconception", 0)
        total_nodes = mastered + partial + misconception

        return {
            "total_nodes": total_nodes,
            "mastered_count": mastered,
            "partial_count": partial,
            "misconception_count": misconception,
            "total_edges": total_edges,
        }
