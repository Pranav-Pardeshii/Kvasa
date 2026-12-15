from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.schemas import ProblemDetails
from app.api.v1.deps import CurrentPrincipal, HttpClientDep, enforce_ai_rate_limit
from app.infrastructure.database.session import get_db_session
from app.modules.sessions.schemas import (
    NudgeResponse,
    SessionCreate,
    SessionDetailResponse,
    SessionEvaluationResponse,
    SessionListResponse,
    SessionTurnCreate,
    TurnExchangeResponse,
    VaultTelemetryResponse,
)
from app.modules.sessions.service import SessionService

router = APIRouter(prefix="/sessions", tags=["sessions"])
DbSession = Annotated[AsyncSession, Depends(get_db_session)]

SESSION_ERRORS: dict[int | str, dict[str, Any]] = {
    400: {"model": ProblemDetails, "description": "Malformed request or inactive session."},
    401: {"model": ProblemDetails, "description": "Authentication required."},
    404: {"model": ProblemDetails, "description": "Session or source not found or access denied."},
    409: {"model": ProblemDetails, "description": "Session evaluation already in progress."},
    422: {"model": ProblemDetails, "description": "Request validation failed."},
    429: {"model": ProblemDetails, "description": "Rate limit exceeded."},
    502: {
        "model": ProblemDetails,
        "description": "Upstream AI service returned an invalid response.",
    },
    503: {"model": ProblemDetails, "description": "Database or external service unavailable."},
}


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        200: {
            "model": SessionDetailResponse,
            "description": "Existing active teaching session resumed.",
        },
        **SESSION_ERRORS,
    },
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def create_session(
    data: SessionCreate,
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
    response: Response,
) -> SessionDetailResponse:
    teaching_session, created = await SessionService(
        session, http_client=http_client
    ).create_session(
        principal.subject,
        data.source_id,
        resume_active=data.resume_active,
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    response.headers["Location"] = f"/api/v1/sessions/{teaching_session.id}"
    return teaching_session


@router.get(
    "",
    responses=SESSION_ERRORS,
)
async def list_sessions(
    principal: CurrentPrincipal,
    session: DbSession,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SessionListResponse:
    return await SessionService(session).list_sessions(
        principal.subject,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/profile",
    responses=SESSION_ERRORS,
)
async def get_vault_telemetry(
    principal: CurrentPrincipal,
    session: DbSession,
) -> VaultTelemetryResponse:
    return await SessionService(session).get_vault_telemetry(principal.subject)


@router.get(
    "/{session_id}",
    responses=SESSION_ERRORS,
)
async def get_session(
    session_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
) -> SessionDetailResponse:
    return await SessionService(session).get_session(principal.subject, session_id)


@router.post(
    "/{session_id}/nudge",
    status_code=status.HTTP_200_OK,
    responses=SESSION_ERRORS,
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def nudge_session(
    session_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
) -> NudgeResponse:
    return await SessionService(session, http_client=http_client).nudge_session(
        principal.subject, session_id
    )


@router.post(
    "/{session_id}/evaluate",
    status_code=status.HTTP_200_OK,
    responses=SESSION_ERRORS,
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def evaluate_session(
    session_id: UUID,
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
) -> SessionEvaluationResponse:
    return await SessionService(session, http_client=http_client).evaluate_session(
        principal.subject, session_id
    )


@router.post(
    "/{session_id}/turns",
    status_code=status.HTTP_200_OK,
    responses=SESSION_ERRORS,
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def submit_turn(
    session_id: UUID,
    data: SessionTurnCreate,
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
) -> TurnExchangeResponse:
    return await SessionService(session, http_client=http_client).submit_turn(
        owner_subject=principal.subject,
        session_id=session_id,
        content=data.content,
        input_mode="text",
    )


@router.post(
    "/{session_id}/voice-turns",
    status_code=status.HTTP_200_OK,
    responses=SESSION_ERRORS,
    dependencies=[Depends(enforce_ai_rate_limit)],
)
async def submit_voice_turn(
    session_id: UUID,
    audio: Annotated[UploadFile, File(description="Voice recording audio file")],
    principal: CurrentPrincipal,
    session: DbSession,
    http_client: HttpClientDep,
) -> TurnExchangeResponse:
    return await SessionService(session, http_client=http_client).submit_voice_turn(
        owner_subject=principal.subject,
        session_id=session_id,
        audio_file=audio,
    )
