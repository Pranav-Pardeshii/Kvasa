from typing import Any, NoReturn
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.infrastructure.integrations.ai.groq_client import GroqClient, GroqServiceError
from app.infrastructure.integrations.jina_reader import JinaReaderClient, JinaReaderError
from app.modules.sources.curated_data import CURATED_ARTICLES
from app.modules.sources.models import Rubric, Source
from app.modules.sources.repository import SourceRepository
from app.modules.sources.schemas import (
    CuratedSourceResponse,
    OffsetPagination,
    SourceCreate,
    SourceDetailResponse,
    SourceListResponse,
    SourceResponse,
)


class SourceService:
    def __init__(
        self,
        session: AsyncSession,
        settings: Settings | None = None,
        jina_client: JinaReaderClient | None = None,
        groq_client: GroqClient | None = None,
    ) -> None:
        self.session = session
        self.repository = SourceRepository(session)
        resolved_settings = settings or get_settings()
        self.jina_client = jina_client or JinaReaderClient(
            base_url=resolved_settings.jina_reader_base_url,
        )
        self.groq_client = groq_client or GroqClient(
            api_key=resolved_settings.groq_api_key,
            model=resolved_settings.groq_llm_model,
        )

    async def ensure_curated_sources_seeded(self) -> None:
        count = await self.repository.count_curated()
        if count >= len(CURATED_ARTICLES):
            return

        for article in CURATED_ARTICLES:
            existing = await self.repository.get_by_id(UUID(article["id"]))
            if existing is None:
                source = Source(
                    id=UUID(article["id"]),
                    owner_subject=None,
                    title=article["title"],
                    url=article.get("url"),
                    domain=article["domain"],
                    content_markdown=article["content_markdown"],
                    is_curated=True,
                )
                await self.repository.create_source(source)
                rubric = Rubric(
                    source_id=source.id,
                    core_concepts=article["rubric"]["core_concepts"],
                    causal_claims=article["rubric"]["causal_claims"],
                    target_jargon=article["rubric"]["target_jargon"],
                    common_misconceptions=article["rubric"]["common_misconceptions"],
                )
                await self.repository.create_rubric(rubric)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()

    async def list_curated(self, domain: str | None = None) -> list[CuratedSourceResponse]:
        await self.ensure_curated_sources_seeded()
        rows = await self.repository.list_curated(domain=domain)
        return [CuratedSourceResponse.model_validate(r) for r in rows]

    async def list_for_owner(
        self,
        owner_subject: str,
        *,
        limit: int,
        offset: int,
    ) -> SourceListResponse:
        rows = await self.repository.list_for_owner(
            owner_subject,
            limit=limit + 1,
            offset=offset,
        )
        has_more = len(rows) > limit
        return SourceListResponse(
            items=[SourceResponse.model_validate(r) for r in rows[:limit]],
            pagination=OffsetPagination(limit=limit, offset=offset, has_more=has_more),
        )

    async def get_detail(self, source_id: UUID, owner_subject: str) -> SourceDetailResponse:
        await self.ensure_curated_sources_seeded()
        source = await self.repository.get_accessible(source_id, owner_subject)
        if source is None:
            self._not_found()
        return SourceDetailResponse.model_validate(source)

    async def get_source_session_context(
        self,
        source_id: UUID,
        caller_subject: str,
    ) -> Any:
        from app.modules.sources.public import SourceSessionContext

        await self.ensure_curated_sources_seeded()
        row = await self.repository.get_source_with_rubric(source_id)
        if row is None:
            return None
        source, rubric = row
        if not source.is_curated and source.owner_subject != caller_subject:
            return None
        jargon = (
            [str(item) for item in rubric.target_jargon] if rubric and rubric.target_jargon else []
        )
        return SourceSessionContext(
            id=source.id,
            title=source.title,
            domain=source.domain,
            is_curated=source.is_curated,
            owner_subject=source.owner_subject,
            target_jargon=jargon,
        )

    async def get_rubric_for_judge(
        self,
        source_id: UUID,
        caller_subject: str,
    ) -> Any:
        from app.modules.sources.public import JudgeRubricContext

        await self.ensure_curated_sources_seeded()
        row = await self.repository.get_source_with_rubric(source_id)
        if row is None:
            return None
        source, rubric = row
        if not source.is_curated and source.owner_subject != caller_subject:
            return None
        if rubric is None:
            return None
        return JudgeRubricContext(
            source_id=source.id,
            title=source.title,
            domain=source.domain,
            core_concepts=[str(x) for x in rubric.core_concepts or []],
            causal_claims=[str(x) for x in rubric.causal_claims or []],
            target_jargon=[str(x) for x in rubric.target_jargon or []],
            common_misconceptions=[str(x) for x in rubric.common_misconceptions or []],
        )

    async def get_rubric_pillars_for_session(
        self, source_id: UUID, caller_subject: str
    ) -> list[str]:
        await self.ensure_curated_sources_seeded()
        row = await self.repository.get_source_with_rubric(source_id)
        if row is None:
            return []
        source, rubric = row
        if not source.is_curated and source.owner_subject != caller_subject:
            return []
        if rubric is None:
            return []
        return [str(x) for x in rubric.core_concepts or []]

    async def create(self, owner_subject: str, data: SourceCreate) -> SourceResponse:
        # Note: External HTTP calls occur outside of any active DB transaction
        title: str
        content_markdown: str
        url: str | None = None

        if data.url:
            try:
                extracted = await self.jina_client.fetch(data.url)
            except JinaReaderError as err:
                raise HTTPException(
                    status_code=err.status_code,
                    detail=err.message,
                ) from err

            url = data.url
            title = data.title or extracted.title
            content_markdown = extracted.content_markdown
        else:
            if not data.title or not data.content_markdown:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail="Title and content_markdown are required when no URL is provided.",
                )
            title = data.title
            content_markdown = data.content_markdown

        # Extract Ground-Truth Rubric via Groq outside DB transaction
        try:
            rubric_payload = await self.groq_client.extract_rubric(title, content_markdown)
        except GroqServiceError as err:
            raise HTTPException(
                status_code=err.status_code,
                detail=err.message,
            ) from err

        # Open DB transaction to persist Source and Rubric atomically
        source = Source(
            owner_subject=owner_subject,
            title=title,
            url=url,
            domain=data.domain,
            content_markdown=content_markdown,
            is_curated=False,
        )
        created_source = await self.repository.create_source(source)
        rubric = Rubric(
            source_id=created_source.id,
            core_concepts=rubric_payload.core_concepts,
            causal_claims=rubric_payload.causal_claims,
            target_jargon=rubric_payload.target_jargon,
            common_misconceptions=rubric_payload.common_misconceptions,
        )
        await self.repository.create_rubric(rubric)
        await self.session.commit()

        # Returns SourceResponse which never exposes hidden rubric fields (FR-003)
        return SourceResponse.model_validate(created_source)

    async def delete(self, source_id: UUID, owner_subject: str) -> None:
        source = await self.repository.get_for_owner(source_id, owner_subject)
        if source is None:
            # Cannot delete another user's source or curated sources
            self._not_found()
        await self.repository.delete(source)
        await self.session.commit()

    async def get_source_titles_and_domains(
        self, source_ids: list[UUID]
    ) -> dict[UUID, tuple[str, str]]:
        return await self.repository.get_titles_and_domains_by_ids(source_ids)

    @staticmethod
    def _not_found() -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source was not found.",
        )
