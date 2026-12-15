"""Unit tests for backend hardening guards (bounds, lifespan seeding, shared HTTP client)."""

from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from app.core.config import Settings
from app.main import create_app
from app.modules.sessions.service import MAX_AUDIO_BYTES, SessionService
from app.modules.sources.public import seed_curated_sources
from app.modules.sources.schemas import SourceCreate
from app.modules.sources.service import SourceService


def test_source_create_content_markdown_max_length() -> None:
    valid = SourceCreate(title="Valid Title", content_markdown="a" * 100_000)
    assert valid.content_markdown is not None
    assert len(valid.content_markdown) == 100_000

    with pytest.raises(ValidationError):
        SourceCreate(title="Too Long", content_markdown="a" * 100_001)


@pytest.mark.asyncio
async def test_submit_voice_turn_rejects_oversized_upload_with_bounded_read() -> None:
    session = AsyncMock()
    session.in_transaction = MagicMock(return_value=False)
    service = SessionService(session, settings=Settings(_env_file=None, groq_api_key="test"))
    service.repository = AsyncMock()
    service.repository.get_session_for_owner.return_value = SimpleNamespace(status="active")

    upload = AsyncMock()
    upload.content_type = "audio/webm"
    upload.filename = "big.webm"
    upload.read = AsyncMock(return_value=b"x" * (MAX_AUDIO_BYTES + 1))

    with pytest.raises(HTTPException) as exc_info:
        await service.submit_voice_turn("owner-1", uuid4(), upload)

    assert exc_info.value.status_code == 400
    assert "10MB" in str(exc_info.value.detail)
    upload.read.assert_awaited_once_with(MAX_AUDIO_BYTES + 1)


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_mime", ["text/plain", "application/octet-stream", "image/png", ""])
async def test_submit_voice_turn_rejects_invalid_media_type_422(bad_mime: str) -> None:
    session = AsyncMock()
    service = SessionService(session, settings=Settings(_env_file=None, groq_api_key="test"))
    service.repository = AsyncMock()
    service.repository.get_session_for_owner.return_value = SimpleNamespace(status="active")

    upload = AsyncMock()
    upload.content_type = bad_mime
    upload.read = AsyncMock()

    with pytest.raises(HTTPException) as exc_info:
        await service.submit_voice_turn("owner-1", uuid4(), upload)

    assert exc_info.value.status_code == 422
    upload.read.assert_not_called()


@pytest.mark.asyncio
async def test_submit_voice_turn_accepts_codec_suffixed_audio_mime() -> None:
    session = AsyncMock()
    session.in_transaction = MagicMock(return_value=False)
    service = SessionService(session, settings=Settings(_env_file=None, groq_api_key="test"))
    service.repository = AsyncMock()
    service.repository.get_session_for_owner.return_value = SimpleNamespace(status="active")
    service.groq_client = AsyncMock()
    service.groq_client.transcribe_audio = AsyncMock(return_value="Explained mechanism clearly.")
    service.submit_turn = AsyncMock(return_value="turn-exchange-ok")  # type: ignore[method-assign]

    upload = AsyncMock()
    upload.content_type = "audio/webm;codecs=opus"
    upload.filename = "voice.webm"
    upload.read = AsyncMock(return_value=b"RIFFdata")

    result = await service.submit_voice_turn("owner-1", uuid4(), upload)
    assert result == "turn-exchange-ok"
    service.groq_client.transcribe_audio.assert_awaited_once_with(
        audio_bytes=b"RIFFdata",
        filename="voice.webm",
        content_type="audio/webm",
    )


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
