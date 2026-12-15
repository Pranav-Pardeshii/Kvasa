"""Unit tests for backend hardening guards (bounds, lifespan seeding, shared HTTP client)."""

from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.main import create_app
from app.modules.sources.public import seed_curated_sources
from app.modules.sources.service import SourceService


@pytest.mark.asyncio
async def test_lifespan_creates_and_closes_shared_http_client() -> None:
    settings = Settings(
        _env_file=None,
        project_name="lifespan-http-test",
        environment="test",
        database_url=None,
        cors_origins=[],
        supabase_url=None,
    )
    application = create_app(settings)
    assert application.state.http_client is None

    async with application.router.lifespan_context(application):
        client = application.state.http_client
        assert isinstance(client, httpx.AsyncClient)
        assert not client.is_closed

    assert client.is_closed
    assert application.state.http_client is None


@pytest.mark.asyncio
async def test_source_read_methods_do_not_call_seeding() -> None:
    session = AsyncMock()
    service = SourceService(session, settings=Settings(_env_file=None))
    service.repository = AsyncMock()
    service.repository.list_curated.return_value = []
    service.repository.get_accessible.return_value = None
    service.repository.get_source_with_rubric.return_value = None
    service.ensure_curated_sources_seeded = AsyncMock()  # type: ignore[method-assign]

    await service.list_curated()
    with pytest.raises(HTTPException):
        await service.get_detail(uuid4(), "owner-1")
    await service.get_source_session_context(uuid4(), "owner-1")
    await service.get_rubric_for_judge(uuid4(), "owner-1")
    await service.get_rubric_pillars_for_session(uuid4(), "owner-1")

    service.ensure_curated_sources_seeded.assert_not_called()


@pytest.mark.asyncio
async def test_seed_curated_sources_handles_per_article_integrity_error() -> None:
    session = AsyncMock()
    session.in_transaction = MagicMock(return_value=True)

    @asynccontextmanager
    async def fake_nested():
        yield

    session.begin_nested = MagicMock(side_effect=lambda: fake_nested())

    call_count = 0

    async def create_source_side_effect(source: object) -> object:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise IntegrityError("INSERT", {}, Exception("duplicate key"))
        return source

    with patch("app.modules.sources.service.SourceRepository") as repo_cls:
        repo = AsyncMock()
        repo.get_source_with_rubric.return_value = None
        repo.create_source.side_effect = create_source_side_effect
        repo_cls.return_value = repo

        await seed_curated_sources(session)

    assert call_count > 1
    assert repo.create_rubric.await_count == call_count - 1
    session.commit.assert_awaited_once()
