"""Tests for readiness health check in app.api.v1.health."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from httpx import ASGITransport, AsyncClient
from sqlalchemy.exc import OperationalError

from app.core.config import Settings
from app.main import create_app


class FakeWorkingConnection:
    async def execute(self, statement: Any) -> None:
        pass


class FakeWorkingEngine:
    @asynccontextmanager
    async def connect(self) -> AsyncIterator[FakeWorkingConnection]:
        yield FakeWorkingConnection()


class FakeFailingEngine:
    @asynccontextmanager
    async def connect(self) -> AsyncIterator[Any]:
        raise OperationalError(
            "statement",
            {},
            Exception("connection failed: password=hunter2 host=10.0.0.5"),
        )
        yield


@asynccontextmanager
async def build_health_client(
    engine: Any,
) -> AsyncIterator[AsyncClient]:
    settings = Settings(
        _env_file=None,
        project_name="test-health-readiness",
        environment="test",
        database_url=None,
        cors_origins=[],
    )
    application = create_app(settings)

    async with application.router.lifespan_context(application):
        # Fake engine is installed after lifespan startup to avoid being overwritten by create_app lifespan.
        application.state.db_engine = engine
        async with AsyncClient(
            transport=ASGITransport(app=application, raise_app_exceptions=False),
            base_url="http://test",
        ) as client:
            yield client


async def test_readiness_with_working_engine_returns_200() -> None:
    async with build_health_client(FakeWorkingEngine()) as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_readiness_with_failing_engine_returns_503_and_leaks_no_sentinels() -> None:
    async with build_health_client(FakeFailingEngine()) as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "reason": "database_unavailable",
    }

    # Sentinel verification (Amendment B): assert neither secret appears anywhere in body or headers
    assert "password=hunter2" not in response.text
    assert "host=10.0.0.5" not in response.text
    for header_name, header_value in response.headers.items():
        assert "password=hunter2" not in header_name
        assert "password=hunter2" not in header_value
        assert "host=10.0.0.5" not in header_name
        assert "host=10.0.0.5" not in header_value


async def test_readiness_with_no_engine_returns_503() -> None:
    async with build_health_client(None) as client:
        response = await client.get("/api/v1/health/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "reason": "database_not_configured",
    }
