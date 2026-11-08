from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ProblemDetails
from app.api.v1.deps import CurrentPrincipal
from app.infrastructure.database.session import get_db_session
from app.modules.projects.schemas import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)
from app.modules.projects.service import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]
PROJECT_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemDetails, "description": "Malformed request."},
    401: {"model": ProblemDetails, "description": "Authentication required."},
    404: {"model": ProblemDetails, "description": "Project not found or not owned by caller."},
    422: {"model": ProblemDetails, "description": "Request validation failed."},
    503: {
        "model": ProblemDetails,
        "description": "Database or authentication provider unavailable.",
    },
}


@router.post(
    "",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    responses=PROJECT_ERRORS,
)
async def create_project(
    data: ProjectCreate,
    principal: CurrentPrincipal,
    session: DbSession,
    response: Response,
) -> ProjectResponse:
    project = await ProjectService(session).create(principal.subject, data)
    response.headers["Location"] = f"/api/v1/projects/{project.id}"
    return project


@router.get(
    "",
    response_model=ProjectListResponse,
    responses=PROJECT_ERRORS,
)
async def list_projects(
    principal: CurrentPrincipal,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProjectListResponse:
    return await ProjectService(session).list(
        principal.subject,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
    responses=PROJECT_ERRORS,
)
async def get_project(
    project_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> ProjectResponse:
    return await ProjectService(session).get(project_id, principal.subject)


@router.patch(
    "/{project_id}",
    response_model=ProjectResponse,
    responses=PROJECT_ERRORS,
)
async def update_project(
    project_id: UUID,
    data: ProjectUpdate,
    principal: CurrentPrincipal,
    session: DbSession,
) -> ProjectResponse:
    return await ProjectService(session).update(project_id, principal.subject, data)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses={
        **PROJECT_ERRORS,
        204: {"description": "Project deleted."},
    },
)
async def delete_project(
    project_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> Response:
    await ProjectService(session).delete(project_id, principal.subject)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
