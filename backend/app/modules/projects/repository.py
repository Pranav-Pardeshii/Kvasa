from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Project


class ProjectRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, project: Project) -> Project:
        self.session.add(project)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def list_for_owner(
        self,
        owner_subject: str,
        *,
        limit: int,
        offset: int,
    ) -> list[Project]:
        statement = (
            select(Project)
            .where(Project.owner_subject == owner_subject)
            .order_by(Project.created_at.desc(), Project.id.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(statement)
        return list(result.all())

    async def get_for_owner(self, project_id: UUID, owner_subject: str) -> Project | None:
        statement = select(Project).where(
            Project.id == project_id,
            Project.owner_subject == owner_subject,
        )
        return await self.session.scalar(statement)

    async def update(self, project: Project, changes: dict[str, object]) -> Project:
        for field, value in changes.items():
            setattr(project, field, value)
        await self.session.flush()
        await self.session.refresh(project)
        return project

    async def delete(self, project: Project) -> None:
        await self.session.delete(project)
        await self.session.flush()
