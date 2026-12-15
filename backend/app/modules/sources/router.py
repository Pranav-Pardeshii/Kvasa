from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ProblemDetails
from app.api.v1.deps import CurrentPrincipal, HttpClientDep, enforce_ai_rate_limit
from app.infrastructure.database.session import get_db_session
from app.modules.sources.schemas import (
    CuratedSourceResponse,
    SourceCreate,
    SourceDetailResponse,
    SourceListResponse,
    SourceResponse,
)
from app.modules.sources.service import SourceService

router = APIRouter(prefix="/sources", tags=["sources"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]

SOURCE_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemDetails, "description": "Malformed request."},
    401: {"model": ProblemDetails, "description": "Authentication required."},
    404: {"model": ProblemDetails, "description": "Source not found or access denied."},
    422: {"model": ProblemDetails, "description": "Request validation failed."},
    429: {"model": ProblemDetails, "description": "Rate limit exceeded."},
    502: {
        "model": ProblemDetails,
        "description": "External ingestion service (Jina Reader) error.",
    },
    503: {"model": ProblemDetails, "description": "Database or external service unavailable."},
}


@router.get(
    "/curated",
    responses=SOURCE_ERRORS,
)
async def list_curated_sources(
    principal: CurrentPrincipal,
    session: DbSession,
    domain: Annotated[str | None, Query(description="Filter by domain")] = None,
) -> list[CuratedSourceResponse]:
    return await SourceService(session).list_curated(domain=domain)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses=SOURCE_ERRORS,
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def create_source(
    data: SourceCreate,
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
    response: Response,
) -> SourceResponse:
    source = await SourceService(session, http_client=http_client).create(principal.subject, data)
    response.headers["Location"] = f"/api/v1/sources/{source.id}"
    return source


@router.get(
    "",
    responses=SOURCE_ERRORS,
)
async def list_sources(
    principal: CurrentPrincipal,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SourceListResponse:
    return await SourceService(session).list_for_owner(
        principal.subject,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{source_id}",
    responses=SOURCE_ERRORS,
)
async def get_source(
    source_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> SourceDetailResponse:
    return await SourceService(session).get_detail(source_id, principal.subject)


@router.delete(
    "/{source_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        **SOURCE_ERRORS,
        204: {"description": "Source deleted."},
    },
)
async def delete_source(
    source_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> Response:
    await SourceService(session).delete(source_id, principal.subject)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
