from collections.abc import AsyncIterator
from dataclasses import dataclass
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings
from app.main import create_app
from app.modules.projects.models import Project


@dataclass
class ProjectTestContext:
    client: AsyncClient
    application: FastAPI
    principal: AuthenticatedPrincipal


@pytest.fixture
async def project_context() -> AsyncIterator[ProjectTestContext]:
    settings = Settings()
    database_url = settings.test_database_url
    if not database_url:
        pytest.skip("Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.")

    subjects = {str(uuid4())}
    principal = AuthenticatedPrincipal(subject=next(iter(subjects)))
    application = create_app(
        settings.model_copy(
            update={
                "project_name": "projects-integration-test",
                "environment": "test",
                "database_url": database_url,
                "cors_origins": [],
                "supabase_url": None,
            }
        )
    )
    application.dependency_overrides[get_current_principal] = lambda: principal

    async with application.router.lifespan_context(application):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as client:
            yield ProjectTestContext(
                client=client,
                application=application,
                principal=principal,
            )

        session_factory: async_sessionmaker | None = getattr(
            application.state,
            "session_factory",
            None,
        )
        if session_factory is not None:
            async with session_factory() as session:
                await session.execute(delete(Project).where(Project.owner_subject.in_(subjects)))
                await session.commit()
