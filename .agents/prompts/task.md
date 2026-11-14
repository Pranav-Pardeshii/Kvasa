# Task Contract: Phase 1 — OpenAPI Contract Sync, Error & CORS Hardening, and Automated Drift Gate

## Goal
Harden RFC 9457 error code mappings (`400`, `422`, `429`, `502`), expose `Retry-After` in CORS headers, document `429`/`502` in router OpenAPI responses, make `backend/scripts/export_openapi.py` deterministic with `project_name="Kvasa"`, generate `frontend/openapi/openapi.json`, enforce zero OpenAPI schema drift via an automated unit test, and fix the stale `["teaching_sessions"]` cache on session retry in `TeachingStudio`.

## Acceptance Checks
1. `Settings.project_name` in `backend/app/core/config.py` defaults to `"Kvasa"`, and `backend/scripts/export_openapi.py` builds the FastAPI app using deterministic default settings (ignoring local `.env` overrides) and exports `frontend/openapi/openapi.json`.
2. `http_exception_handler` in `backend/app/core/exceptions.py` maps `400` -> `"bad_request"`, `401` -> `"authentication_required"`, `403` -> `"insufficient_permissions"`, `404` -> `"resource_not_found"`, `409` -> `"resource_conflict"`, `422` -> `"validation_error"`, `429` -> `"rate_limit_exceeded"`, `502` -> `"bad_gateway"`, and `503` -> `"service_unavailable"`.
3. `CORSMiddleware` in `backend/app/main.py` includes `"Retry-After"` in `expose_headers` alongside `"X-Request-ID"` and `"Location"`.
4. `SOURCE_ERRORS` (`backend/app/modules/sources/router.py`) and `SESSION_ERRORS` (`backend/app/modules/sessions/router.py`) document HTTP `429` and `502` with `ProblemDetails`.
5. `TeachingStudio.handleRetry` (`frontend/src/features/sessions/pages/teaching-studio.tsx`) invokes `onProfileRefresh?.()` after creating a retry session so `["teaching_sessions"]` is invalidated.
6. New unit test `backend/tests/unit/test_openapi_contract.py` verifies that `frontend/openapi/openapi.json` exists, is valid JSON, contains all `/api/v1/sources`, `/api/v1/sessions`, `/api/v1/graph`, and `/api/v1/health` routes, and matches the live `create_app(...)` OpenAPI schema with zero drift.
7. `python scripts/check.py` passes all 8 steps with 0 errors and 0 skipped tests.

## Files Allowed to Change
- `.agents/prompts/task.md`
- `backend/app/core/config.py`
- `backend/app/core/exceptions.py`
- `backend/app/main.py`
- `backend/app/modules/sources/router.py`
- `backend/app/modules/sessions/router.py`
- `backend/scripts/export_openapi.py`
- `backend/tests/test_error_handling.py`
- `backend/tests/unit/test_openapi_contract.py`
- `frontend/openapi/openapi.json`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/sessions.test.tsx`
- `docs/PROGRESS.md`

## Files Forbidden to Change
- `backend/migrations/**`
- `backend/pyproject.toml`
- `frontend/package.json`
- `docs/PRD.md`
- `docs/DECISIONS.md`

## Out of Scope
- Rate limiting implementation (Phase 2).
- Dockerfiles and Nginx configuration (Phase 3).
- Playwright E2E test suite (Phase 4).

## Verify With
- `cd backend && uv run --locked python scripts/export_openapi.py`
- `python scripts/check.py`