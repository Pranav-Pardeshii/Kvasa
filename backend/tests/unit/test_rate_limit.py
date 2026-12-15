"""Unit and integration tests for sliding-window rate limiting on AI endpoints."""

from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.api.v1.deps import AuthenticatedPrincipal, get_current_principal
from app.core.config import Settings
from app.core.rate_limit import SlidingWindowRateLimiter
from app.infrastructure.database.session import get_db_session
from app.main import create_app
from app.modules.sessions.schemas import (
    NudgeResponse,
    SessionDetailResponse,
    SessionTurnResponse,
)
from app.modules.sources.schemas import SourceResponse


def test_sliding_window_allows_up_to_max_and_blocks_exceeded() -> None:
    current_time = 1000.0

    def fake_clock() -> float:
        return current_time

    limiter = SlidingWindowRateLimiter(
        max_requests=3,
        window_seconds=30,
        clock=fake_clock,
    )

    # First 3 requests must be allowed
    assert limiter.check("user-1") == (True, 0)
    assert limiter.check("user-1") == (True, 0)
    assert limiter.check("user-1") == (True, 0)

    # 4th request must be rejected with retry_after == 30
    allowed, retry_after = limiter.check("user-1")
    assert allowed is False
    assert retry_after == 30


def test_sliding_window_advancing_clock_allows_requests_again() -> None:
    current_time = 100.0

    def fake_clock() -> float:
        return current_time

    limiter = SlidingWindowRateLimiter(
        max_requests=2,
        window_seconds=10,
        clock=fake_clock,
    )

    assert limiter.check("user-1") == (True, 0)
    assert limiter.check("user-1") == (True, 0)

    # Blocked at current time
    allowed, retry_after = limiter.check("user-1")
    assert allowed is False
    assert retry_after == 10

    # Advance clock by 4 seconds (still in window, retry_after should be 6)
    current_time = 104.0
    allowed, retry_after = limiter.check("user-1")
    assert allowed is False
    assert retry_after == 6

    # Advance clock past the first window item (100.0 + 10 = 110.0)
    current_time = 110.1
    # One slot freed up
    assert limiter.check("user-1") == (True, 0)


def test_per_principal_isolation() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=2, window_seconds=60)

    # User A uses quota
    assert limiter.check("user-a") == (True, 0)
    assert limiter.check("user-a") == (True, 0)
    assert limiter.check("user-a")[0] is False

    # User B is completely unaffected
    assert limiter.check("user-b") == (True, 0)
    assert limiter.check("user-b") == (True, 0)
    assert limiter.check("user-b")[0] is False


def test_bounded_key_eviction_when_max_tracked_keys_reached() -> None:
    current_time = 100.0

    def fake_clock() -> float:
        return current_time

    limiter = SlidingWindowRateLimiter(
        max_requests=5,
        window_seconds=10,
        max_tracked_keys=3,
        clock=fake_clock,
    )

    # Fill capacity (3 keys)
    limiter.check("user-1")
    limiter.check("user-2")
    limiter.check("user-3")
    assert len(limiter._windows) == 3

    # Advance past window so keys become stale
    current_time = 115.0
    # Adding user-4 should purge stale keys 1, 2, 3
    limiter.check("user-4")
    assert "user-1" not in limiter._windows
    assert "user-2" not in limiter._windows
    assert "user-3" not in limiter._windows
    assert "user-4" in limiter._windows

    # Now add active keys up to capacity without expiring
    current_time = 120.0
    limiter.check("user-5")
    limiter.check("user-6")
    assert len(limiter._windows) == 3
    assert set(limiter._windows.keys()) == {"user-4", "user-5", "user-6"}

    # Adding user-7 when all 3 keys are active should evict the oldest key (user-4)
    limiter.check("user-7")
    assert len(limiter._windows) == 3
    assert "user-4" not in limiter._windows
    assert "user-7" in limiter._windows


def test_disabled_limiter_allows_all() -> None:
    limiter = SlidingWindowRateLimiter(max_requests=0, window_seconds=0)
    for _ in range(10):
        assert limiter.check("user-1") == (True, 0)


@pytest.mark.asyncio
async def test_endpoint_rate_limit_enforcement_returns_429_problem_details() -> None:
    settings = Settings(
        _env_file=None,
        project_name="rate-limit-test",
        environment="test",
        database_url=None,
        cors_origins=["http://localhost:5173"],
        supabase_url=None,
        ai_rate_limit_requests=2,
        ai_rate_limit_window_seconds=60,
    )
    application = create_app(settings)

    principal_a = AuthenticatedPrincipal(subject="principal-user-a")
    principal_b = AuthenticatedPrincipal(subject="principal-user-b")
    active_principal = principal_a

    application.dependency_overrides[get_current_principal] = lambda: active_principal
    application.dependency_overrides[get_db_session] = lambda: AsyncMock()

    now = datetime.now(timezone.utc)
    mock_source_response = SourceResponse(
        id=uuid4(),
        title="Test Ingested Article",
        url=None,
        domain="tech",
        is_curated=False,
        created_at=now,
        updated_at=now,
    )

    with patch(
        "app.modules.sources.router.SourceService.create",
        new_callable=AsyncMock,
        return_value=mock_source_response,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as client:
            payload = {
                "title": "Test Ingested Article",
                "domain": "tech",
                "content_markdown": "# Markdown Content\n\nExplanation of consensus mechanisms.",
            }

            # Request 1 for User A: Allowed (HTTP 201)
            resp1 = await client.post("/api/v1/sources", json=payload)
            assert resp1.status_code == 201

            # Request 2 for User A: Allowed (HTTP 201)
            resp2 = await client.post("/api/v1/sources", json=payload)
            assert resp2.status_code == 201

            # Request 3 for User A: Rate limited! (HTTP 429)
            resp3 = await client.post("/api/v1/sources", json=payload)
            assert resp3.status_code == 429
            assert resp3.headers["content-type"].startswith("application/problem+json")
            assert "Retry-After" in resp3.headers
            assert int(resp3.headers["Retry-After"]) >= 1

            data = resp3.json()
            assert data["status"] == 429
            assert data["code"] == "rate_limit_exceeded"
            assert "Rate limit exceeded" in data["detail"]
            assert "request_id" in data
            assert resp3.headers.get("X-Request-ID") == data["request_id"]

            # User B makes a request: Should be allowed (isolated quota)
            active_principal = principal_b
            resp_b = await client.post("/api/v1/sources", json=payload)
            assert resp_b.status_code == 201


@pytest.mark.asyncio
async def test_nudge_endpoint_enforces_rate_limit_429() -> None:
    settings = Settings(
        _env_file=None,
        project_name="rate-limit-nudge-test",
        environment="test",
        database_url=None,
        cors_origins=["http://localhost:5173"],
        supabase_url=None,
        ai_rate_limit_requests=1,
        ai_rate_limit_window_seconds=60,
    )
    application = create_app(settings)
    principal = AuthenticatedPrincipal(subject="nudge-user")
    application.dependency_overrides[get_current_principal] = lambda: principal
    application.dependency_overrides[get_db_session] = lambda: AsyncMock()

    now = datetime.now(timezone.utc)
    session_id = uuid4()
    mock_nudge = NudgeResponse(
        student_turn=SessionTurnResponse(
            id=uuid4(),
            role="student",
            content="Can you explain that missing mechanism?",
            flagged_jargon=[],
            input_mode="text",
            turn_order=2,
            created_at=now,
        ),
        ready_to_verify=False,
        missing_topic_hooks=["preventing election ties"],
        flagged_tension=None,
        can_continue_in_session=True,
    )

    with patch(
        "app.modules.sessions.router.SessionService.nudge_session",
        new_callable=AsyncMock,
        return_value=mock_nudge,
    ):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as client:
            r1 = await client.post(f"/api/v1/sessions/{session_id}/nudge")
            assert r1.status_code == 200
            r2 = await client.post(f"/api/v1/sessions/{session_id}/nudge")
            assert r2.status_code == 429
            assert r2.headers["content-type"].startswith("application/problem+json")


@pytest.mark.asyncio
async def test_create_session_endpoint_enforces_rate_limit_429() -> None:
    settings = Settings(
        _env_file=None,
        project_name="rate-limit-create-session-test",
        environment="test",
        database_url=None,
        cors_origins=["http://localhost:5173"],
        supabase_url=None,
        ai_rate_limit_requests=1,
        ai_rate_limit_window_seconds=60,
    )
    application = create_app(settings)
    principal = AuthenticatedPrincipal(subject="create-session-user")
    application.dependency_overrides[get_current_principal] = lambda: principal
    application.dependency_overrides[get_db_session] = lambda: AsyncMock()

    now = datetime.now(timezone.utc)
    source_id = uuid4()
    mock_session = SessionDetailResponse(
        id=uuid4(),
        source_id=source_id,
        source_title="Raft Consensus",
        domain="tech",
        status="active",
        comprehension_stage="confused",
        turns=[],
        created_at=now,
        updated_at=now,
    )

    with patch(
        "app.modules.sessions.router.SessionService.create_session",
        new_callable=AsyncMock,
        return_value=(mock_session, True),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=application),
            base_url="http://test",
        ) as client:
            r1 = await client.post(
                "/api/v1/sessions",
                json={"source_id": str(source_id)},
            )
            assert r1.status_code == 201

            r2 = await client.post(
                "/api/v1/sessions",
                json={"source_id": str(source_id)},
            )
            assert r2.status_code == 429
            assert r2.headers["content-type"].startswith("application/problem+json")
            assert "Retry-After" in r2.headers
            assert int(r2.headers["Retry-After"]) >= 1

            data = r2.json()
            assert data["status"] == 429
            assert data["code"] == "rate_limit_exceeded"
            assert "Rate limit exceeded" in data["detail"]
            assert "request_id" in data
            assert r2.headers.get("X-Request-ID") == data["request_id"]
