from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sources.schemas import (
    CuratedSourceResponse,
    SourceCreate,
    SourceDetailResponse,
    SourceListResponse,
    SourceResponse,
)


@dataclass(frozen=True)
class SourceSessionContext:
    id: UUID
    title: str
    domain: str
    is_curated: bool
    owner_subject: str | None
    target_jargon: list[str]


async def get_source_for_session(
    session: AsyncSession,
    source_id: UUID,
    caller_subject: str,
) -> SourceSessionContext | None:
    from app.modules.sources.service import SourceService

    return await SourceService(session).get_source_session_context(source_id, caller_subject)


__all__ = [
    "CuratedSourceResponse",
    "SourceCreate",
    "SourceDetailResponse",
    "SourceListResponse",
    "SourceResponse",
    "SourceSessionContext",
    "get_source_for_session",
]
