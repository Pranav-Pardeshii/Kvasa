# Task Contract: Phase 2 — Abuse Protection & Per-Principal Rate Limiting on AI Endpoints

## Goal
Implement a zero-dependency, per-principal sliding-window rate limiter (`SlidingWindowRateLimiter`) for all expensive AI-backed endpoints (`POST /api/v1/sources`, `POST /api/v1/sessions/{session_id}/turns`, `POST /api/v1/sessions/{session_id}/voice-turns`, `POST /api/v1/sessions/{session_id}/evaluate`), returning RFC 9457 HTTP 429 Problem Details with `code: "rate_limit_exceeded"` and a `Retry-After` header when exceeded.

## Acceptance Checks
1. `Settings` (`backend/app/core/config.py`) defines `ai_rate_limit_requests: int = 20` and `ai_rate_limit_window_seconds: int = 60` (and `.env.example` documents `APP_AI_RATE_LIMIT_REQUESTS` and `APP_AI_RATE_LIMIT_WINDOW_SECONDS`).
2. `backend/app/core/rate_limit.py` implements `SlidingWindowRateLimiter` using `time.monotonic()` and `collections.deque`, with bounded key eviction to prevent unbounded memory growth, returning `(allowed: bool, retry_after_seconds: int)`.
3. `create_app` (`backend/app/main.py`) initializes `application.state.ai_rate_limiter = SlidingWindowRateLimiter(max_requests=resolved_settings.ai_rate_limit_requests, window_seconds=resolved_settings.ai_rate_limit_window_seconds)`.
4. `backend/app/api/v1/deps.py` provides `enforce_ai_rate_limit` (`AIRateLimitDep`) which checks `request.app.state.ai_rate_limiter` for `principal.subject` and raises `HTTPException(status_code=429, detail="Rate limit exceeded for AI operations. Please wait before retrying.", headers={"Retry-After": str(retry_after)})` when the limit is exceeded.
5. `enforce_ai_rate_limit` is wired into `POST /api/v1/sources`, `POST /api/v1/sessions/{session_id}/turns`, `POST /api/v1/sessions/{session_id}/voice-turns`, and `POST /api/v1/sessions/{session_id}/evaluate`.
6. Unit tests in `backend/tests/unit/test_rate_limit.py` verify sliding-window enforcement, window expiration recovery, per-principal isolation, bounded key eviction, and `429` Problem Details + `Retry-After` header on AI endpoints.
7. `frontend/openapi/openapi.json` remains 100% synchronized with `export_openapi.py`, and `python scripts/check.py` passes all 8 gates with 0 errors and 0 skipped tests.

## Files Allowed to Change
- `.agents/prompts/task.md`
- `.env.example`
- `backend/app/core/config.py`
- `backend/app/core/rate_limit.py`
- `backend/app/main.py`
- `backend/app/api/v1/deps.py`
- `backend/app/modules/sources/router.py`
- `backend/app/modules/sessions/router.py`
- `backend/tests/unit/test_rate_limit.py`
- `frontend/openapi/openapi.json`
- `docs/PROGRESS.md`

## Files Forbidden to Change
- `backend/migrations/**`
- `backend/pyproject.toml`
- `frontend/package.json`
- `docs/PRD.md`
- `docs/DECISIONS.md`

## Out of Scope
- External Redis/distributed rate-limiting infrastructure (explicitly excluded per `ADR-010` and `docs/API.md` §12).
- Dockerfiles and Nginx configuration (Phase 3).
- Playwright E2E test suite (Phase 4).

## Verify With
- `cd backend && uv run --locked python scripts/export_openapi.py`
- `python scripts/check.py`