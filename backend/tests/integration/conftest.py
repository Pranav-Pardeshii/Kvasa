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
from app.modules.knowledge_graph.models import ConceptEdge, ConceptNode
from app.modules.sessions.models import TeachingSession
from app.modules.sources.models import Source


@dataclass
class SourceTestContext:
    client: AsyncClient
    application: FastAPI
    principal: AuthenticatedPrincipal
    subjects: set[str]


@pytest.fixture
async def source_context() -> AsyncIterator[SourceTestContext]:
    settings = Settings()
    database_url = settings.test_database_url
    if not database_url:
        pytest.skip("Set APP_TEST_DATABASE_URL to an isolated PostgreSQL test database.")

    subjects = {str(uuid4())}
    principal = AuthenticatedPrincipal(subject=next(iter(subjects)))
    application = create_app(
        settings.model_copy(
            update={
                "project_name": "sources-integration-test",
                "environment": "test",
                "database_url": database_url,
                "cors_origins": [],
                "supabase_url": None,
                "groq_api_key": "test-groq-key",
            }
        )
    )
    application.dependency_overrides[get_current_principal] = lambda: principal

    async with application.router.lifespan_context(application):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as client:
            yield SourceTestContext(
                client=client,
                application=application,
                principal=principal,
                subjects=subjects,
            )

        session_factory: async_sessionmaker | None = getattr(
            application.state,
            "session_factory",
            None,
        )
        if session_factory is not None:
            async with session_factory() as session:
                await session.execute(
                    delete(ConceptEdge).where(ConceptEdge.owner_subject.in_(subjects))
                )
                await session.execute(
                    delete(ConceptNode).where(ConceptNode.owner_subject.in_(subjects))
                )
                await session.execute(
                    delete(TeachingSession).where(TeachingSession.owner_subject.in_(subjects))
                )
                await session.execute(delete(Source).where(Source.owner_subject.in_(subjects)))
                await session.commit()
