from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.sources.models import Rubric, Source


class SourceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_source(self, source: Source) -> Source:
        self.session.add(source)
        await self.session.flush()
        await self.session.refresh(source)
        return source

    async def create_rubric(self, rubric: Rubric) -> Rubric:
        self.session.add(rubric)
        await self.session.flush()
        await self.session.refresh(rubric)
        return rubric

    async def get_by_id(self, source_id: UUID) -> Source | None:
        statement = select(Source).where(Source.id == source_id)
        return await self.session.scalar(statement)

    async def get_titles_and_domains_by_ids(
        self, source_ids: list[UUID]
    ) -> dict[UUID, tuple[str, str]]:
        if not source_ids:
            return {}
        statement = select(Source.id, Source.title, Source.domain).where(Source.id.in_(source_ids))
        result = await self.session.execute(statement)
        return {row[0]: (row[1], row[2]) for row in result.all()}

    async def get_source_with_rubric(self, source_id: UUID) -> tuple[Source, Rubric | None] | None:
        statement = (
            select(Source, Rubric)
            .outerjoin(Rubric, Rubric.source_id == Source.id)
            .where(Source.id == source_id)
        )
        result = await self.session.execute(statement)
        row = result.first()
        if row is None:
            return None
        return row[0], row[1]

    async def get_for_owner(self, source_id: UUID, owner_subject: str) -> Source | None:
        statement = select(Source).where(
            Source.id == source_id,
            Source.owner_subject == owner_subject,
        )
        return await self.session.scalar(statement)

    async def get_accessible(self, source_id: UUID, owner_subject: str) -> Source | None:
        statement = select(Source).where(
            Source.id == source_id,
            (Source.owner_subject == owner_subject) | (Source.is_curated.is_(True)),
        )
        return await self.session.scalar(statement)

    async def list_for_owner(
        self,
        owner_subject: str,
        *,
        limit: int,
        offset: int,
    ) -> list[Source]:
        statement = (
            select(Source)
            .where(Source.owner_subject == owner_subject, Source.is_curated.is_(False))
            .order_by(Source.created_at.desc(), Source.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def list_curated(self, domain: str | None = None) -> list[Source]:
        statement = select(Source).where(Source.is_curated.is_(True))
        if domain:
            statement = statement.where(Source.domain == domain)
        statement = statement.order_by(Source.created_at.asc(), Source.id.asc())
        result = await self.session.scalars(statement)
        return list(result.all())

    async def count_curated(self) -> int:
        statement = select(func.count(Source.id)).where(Source.is_curated.is_(True))
        return (await self.session.scalar(statement)) or 0

    async def delete(self, source: Source) -> None:
        await self.session.delete(source)
        await self.session.flush()
