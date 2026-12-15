from typing import Any, NoReturn
from uuid import UUID

import httpx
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
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        self.session = session
        self.repository = SourceRepository(session)
        resolved_settings = settings or get_settings()
        self.jina_client = jina_client or JinaReaderClient(
            base_url=resolved_settings.jina_reader_base_url,
            http_client=http_client,
        )
        self.groq_client = groq_client or GroqClient(
            api_key=resolved_settings.groq_api_key,
            model=resolved_settings.groq_llm_model,
            director_model=resolved_settings.groq_director_model,
            http_client=http_client,
        )

    async def ensure_curated_sources_seeded(self) -> None:
        for article in CURATED_ARTICLES:
            source_id = UUID(article["id"])
            rubric_data = article["rubric"]
            try:
                async with self.session.begin_nested():
                    row = await self.repository.get_source_with_rubric(source_id)
                    if row is None:
                        source = Source(
                            id=source_id,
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
                            core_concepts=rubric_data["core_concepts"],
                            topic_hooks=rubric_data["topic_hooks"],
                            causal_claims=rubric_data["causal_claims"],
                            target_jargon=rubric_data["target_jargon"],
                            common_misconceptions=rubric_data["common_misconceptions"],
                        )
                        await self.repository.create_rubric(rubric)
                    else:
                        existing_source, existing_rubric = row
                        if (
                            existing_source.title != article["title"]
                            or existing_source.content_markdown != article["content_markdown"]
                            or existing_source.domain != article["domain"]
                            or existing_source.url != article.get("url")
                        ):
                            existing_source.title = article["title"]
                            existing_source.content_markdown = article["content_markdown"]
                            existing_source.domain = article["domain"]
                            existing_source.url = article.get("url")
                            await self.session.flush()
                        if existing_rubric is None:
                            rubric = Rubric(
                                source_id=existing_source.id,
                                core_concepts=rubric_data["core_concepts"],
                                topic_hooks=rubric_data["topic_hooks"],
                                causal_claims=rubric_data["causal_claims"],
                                target_jargon=rubric_data["target_jargon"],
                                common_misconceptions=rubric_data["common_misconceptions"],
                            )
                            await self.repository.create_rubric(rubric)
                        elif (
                            not existing_rubric.topic_hooks
                            or existing_rubric.core_concepts != rubric_data["core_concepts"]
                            or existing_rubric.topic_hooks != rubric_data["topic_hooks"]
                            or existing_rubric.causal_claims != rubric_data["causal_claims"]
                            or existing_rubric.target_jargon != rubric_data["target_jargon"]
                            or existing_rubric.common_misconceptions
                            != rubric_data["common_misconceptions"]
                        ):
                            existing_rubric.core_concepts = rubric_data["core_concepts"]
                            existing_rubric.topic_hooks = rubric_data["topic_hooks"]
                            existing_rubric.causal_claims = rubric_data["causal_claims"]
                            existing_rubric.target_jargon = rubric_data["target_jargon"]
                            existing_rubric.common_misconceptions = rubric_data[
                                "common_misconceptions"
                            ]
                            await self.session.flush()
            except IntegrityError:
                # Concurrent replica startup already inserted/updated this article; savepoint rolled back safely.
                continue

        if self.session.in_transaction():
            await self.session.commit()

    async def list_curated(self, domain: str | None = None) -> list[CuratedSourceResponse]:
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

        row = await self.repository.get_source_with_rubric(source_id)
        if row is None:
            return None
        source, rubric = row
        if not source.is_curated and source.owner_subject != caller_subject:
            return None
        if rubric is None:
            return None
        concepts = [str(x) for x in rubric.core_concepts or []]
        hooks = [str(x) for x in rubric.topic_hooks or []]
        if len(hooks) < len(concepts):
            hooks.extend(f"mechanism area {i + 1}" for i in range(len(hooks), len(concepts)))
        elif len(hooks) > len(concepts):
            hooks = hooks[: len(concepts)]
        return JudgeRubricContext(
            source_id=source.id,
            title=source.title,
            domain=source.domain,
            core_concepts=concepts,
            topic_hooks=hooks,
            causal_claims=[str(x) for x in rubric.causal_claims or []],
            target_jargon=[str(x) for x in rubric.target_jargon or []],
            common_misconceptions=[str(x) for x in rubric.common_misconceptions or []],
        )

    async def get_rubric_pillars_for_session(
        self, source_id: UUID, caller_subject: str
    ) -> list[str]:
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
            topic_hooks=rubric_payload.topic_hooks,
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
