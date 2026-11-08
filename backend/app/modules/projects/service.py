from typing import NoReturn
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.projects.models import Project
from app.modules.projects.repository import ProjectRepository
from app.modules.projects.schemas import (
    OffsetPagination,
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)


class ProjectService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = ProjectRepository(session)
        self.session = session

    async def create(
        self,
        owner_subject: str,
        data: ProjectCreate,
    ) -> ProjectResponse:
        async with self.session.begin():
            project = Project(
                owner_subject=owner_subject,
                name=data.name,
                description=data.description,
            )
            created = await self.repository.create(project)
        return ProjectResponse.model_validate(created)

    async def list(
        self,
        owner_subject: str,
        *,
        limit: int,
        offset: int,
    ) -> ProjectListResponse:
        rows = await self.repository.list_for_owner(
            owner_subject,
            limit=limit + 1,
            offset=offset,
        )
        has_more = len(rows) > limit
        return ProjectListResponse(
            items=[ProjectResponse.model_validate(row) for row in rows[:limit]],
            pagination=OffsetPagination(limit=limit, offset=offset, has_more=has_more),
        )

    async def get(self, project_id: UUID, owner_subject: str) -> ProjectResponse:
        project = await self.repository.get_for_owner(project_id, owner_subject)
        if project is None:
            self._not_found()
        return ProjectResponse.model_validate(project)

    async def update(
        self,
        project_id: UUID,
        owner_subject: str,
        data: ProjectUpdate,
    ) -> ProjectResponse:
        async with self.session.begin():
            project = await self.repository.get_for_owner(project_id, owner_subject)
            if project is None:
                self._not_found()
            updated = await self.repository.update(
                project,
                data.model_dump(exclude_unset=True),
            )
        return ProjectResponse.model_validate(updated)

    async def delete(self, project_id: UUID, owner_subject: str) -> None:
        async with self.session.begin():
            project = await self.repository.get_for_owner(project_id, owner_subject)
            if project is None:
                self._not_found()
            await self.repository.delete(project)

    @staticmethod
    def _not_found() -> NoReturn:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project was not found.",
        )
