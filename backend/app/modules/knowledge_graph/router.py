from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ProblemDetails
from app.api.v1.deps import CurrentPrincipal
from app.infrastructure.database.session import get_db_session
from app.modules.knowledge_graph.schemas import (
    ConceptNodeDetailResponse,
    ConceptNodeStatus,
    DomainType,
    KnowledgeGraphResponse,
)
from app.modules.knowledge_graph.service import KnowledgeGraphService

router = APIRouter(prefix="/graph", tags=["graph"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]

GRAPH_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemDetails, "description": "Malformed request."},
    401: {"model": ProblemDetails, "description": "Authentication required."},
    404: {"model": ProblemDetails, "description": "Concept node not found or access denied."},
    422: {"model": ProblemDetails, "description": "Request validation failed."},
    503: {"model": ProblemDetails, "description": "Database or external service unavailable."},
}


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    responses=GRAPH_ERRORS,
)
async def get_knowledge_graph(
    principal: CurrentPrincipal,
    session: DbSession,
    status: Annotated[ConceptNodeStatus | None, Query()] = None,
    domain: Annotated[DomainType | None, Query()] = None,
) -> KnowledgeGraphResponse:
    """Retrieve personal knowledge graph containing nodes, synthesized edges, stats, and vault telemetry."""
    return await KnowledgeGraphService(session).get_knowledge_graph(
        owner_subject=principal.subject,
        status_filter=status,
        domain_filter=domain,
    )


@router.get(
    "/nodes/{node_id}",
    status_code=status.HTTP_200_OK,
    responses=GRAPH_ERRORS,
)
async def get_concept_node_detail(
    node_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> ConceptNodeDetailResponse:
    """Retrieve detailed information for a single concept node with all connected semantic edges."""
    return await KnowledgeGraphService(session).get_node_detail(
        owner_subject=principal.subject,
        node_id=node_id,
    )


__all__ = ["router"]
