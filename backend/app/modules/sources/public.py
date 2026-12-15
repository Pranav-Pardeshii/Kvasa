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


@dataclass(frozen=True)
class JudgeRubricContext:
    source_id: UUID
    title: str
    domain: str
    core_concepts: list[str]
    topic_hooks: list[str]
    causal_claims: list[str]
    target_jargon: list[str]
    common_misconceptions: list[str]


async def get_source_for_session(
    session: AsyncSession,
    source_id: UUID,
    caller_subject: str,
) -> SourceSessionContext | None:
    from app.modules.sources.service import SourceService

    return await SourceService(session).get_source_session_context(source_id, caller_subject)


async def get_rubric_for_judge(
    session: AsyncSession,
    source_id: UUID,
    caller_subject: str,
) -> JudgeRubricContext | None:
    from app.modules.sources.service import SourceService

    return await SourceService(session).get_rubric_for_judge(source_id, caller_subject)


async def get_rubric_pillars_for_session(
    session: AsyncSession,
    source_id: UUID,
    caller_subject: str,
) -> list[str]:
    from app.modules.sources.service import SourceService

    return await SourceService(session).get_rubric_pillars_for_session(source_id, caller_subject)


async def get_source_titles_and_domains(
    session: AsyncSession,
    source_ids: list[UUID],
) -> dict[UUID, tuple[str, str]]:
    from app.modules.sources.service import SourceService

    return await SourceService(session).get_source_titles_and_domains(source_ids)


async def seed_curated_sources(session: AsyncSession) -> None:
    from app.modules.sources.service import SourceService

    await SourceService(session).ensure_curated_sources_seeded()


__all__ = [
    "CuratedSourceResponse",
    "JudgeRubricContext",
    "SourceCreate",
    "SourceDetailResponse",
    "SourceListResponse",
    "SourceResponse",
    "SourceSessionContext",
    "get_rubric_for_judge",
    "get_rubric_pillars_for_session",
    "get_source_for_session",
    "get_source_titles_and_domains",
    "seed_curated_sources",
]
