# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Phase 1 Complete — OpenAPI Contract Sync, Error & CORS Hardening, and Automated Drift Gate
- **Current milestone:** Phase 1: OpenAPI Contract Sync & Hardening
- **Last updated:** 2026-11-14
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** OpenAPI contract synchronization, RFC 9457 error code hardening, CORS header exposure, deterministic OpenAPI schema generation, automated drift gating, and session retry cache invalidation.

**Overall implementation state:** All 4 slices plus deep audit hardening pass and Phase 1 (OpenAPI Contract Sync, Error & CORS Hardening, and Automated Drift Gate) are 100% complete and verified. Configured default `project_name` to `"Kvasa"` in `backend/app/core/config.py`. Expanded RFC 9457 error mapping in `http_exception_handler` to explicitly map status codes 400 (`bad_request`), 401 (`authentication_required`), 403 (`insufficient_permissions`), 404 (`resource_not_found`), 409 (`resource_conflict`), 422 (`validation_error`), 429 (`rate_limit_exceeded`), 502 (`bad_gateway`), and 503 (`service_unavailable`), falling back to `request_failed`. Added CORS `expose_headers` support for `Retry-After`. Synchronized router OpenAPI error responses for `sources` (429) and `sessions` (429, 502). Made OpenAPI export deterministic in `backend/scripts/export_openapi.py` with automated Prettier alignment, exported `frontend/openapi/openapi.json`, and added automated drift detection in `backend/tests/unit/test_openapi_contract.py` asserting zero drift against live app routes and `ProblemDetails` presence. Fixed stale `["teaching_sessions"]` TanStack Query cache on session retry in `TeachingStudio.handleRetry` by calling `onProfileRefresh?.()` after creating a retry session. All 8 verification steps in `python scripts/check.py` pass with 124 backend tests and 31 frontend tests (0 skipped, 0 errors).

## 3. Completed Milestones

| Milestone | Status | Verification |
|---|---|---|
| Project-specific PRD (`FR-001` to `FR-010`, `AC-001` to `AC-010`) | Completed | Document review (`docs/PRD.md`) |
| Architecture review & ADRs (`ADR-011` to `ADR-014`) | Completed | Document review (`docs/DECISIONS.md`) |
| Product & Design context established | Completed | `.agents/context/PRODUCT.md`, `.agents/context/DESIGN.md` |
| Foundation Quality Gates | Completed | `python scripts/check.py` passed |
| Slice 1: Sources Ingestion, Curated Feed & Cognitive Studio Reader | Completed | `python scripts/check.py` passed (60 backend tests, 6 frontend tests, 0 skipped) |
| Slice 2: Epistemically Isolated Student AI & Voice Studio | Completed | `python scripts/check.py` passed (76 backend tests, 15 frontend tests, 0 skipped, 90% coverage) |
| Slice 3: Judge Agent Evaluation & Cognitive Studio UI Overhaul | Completed | `python scripts/check.py` passed (87 backend tests, 20 frontend tests, 0 skipped) |
| Hardened AI Integration Layer & Fail-Fast Groq HTTP 503 Architecture | Completed | Removed fake fallbacks; enforced HTTP 503 with typed `GroqServiceError`; standardized on `APP_GROQ_API_KEY`; mock transport in tests; fixed Studio Brain Meter UI button |
| Slice 4: Personal Knowledge Graph, Semantic Edge Synthesis & Interactive Graph Canvas | Completed | `python scripts/check.py` passed (114 backend tests, 25 frontend tests, 0 skipped, 92% coverage) |
| Production Hardening, Transaction Safety & Session History UI Pass | Completed | `python scripts/check.py` passed (118 backend tests, 29 frontend tests, 0 skipped, 92% coverage) |
| Deep Audit & Production Hardening Pass (Concurrency, High-Water Mastery, SSRF, Cache) | Completed | `python scripts/check.py` passed |
| Phase 1: OpenAPI Contract Sync, Error & CORS Hardening, and Automated Drift Gate | Completed | `python scripts/check.py` passed (124 backend tests, 31 frontend tests, 0 skipped, 92% coverage) |
| Deployment validation | Pending | Scheduled next |

## 4. Current Work

- **Active task:** Phase 1 Complete (OpenAPI Contract Sync, Error & CORS Hardening, and Automated Drift Gate).
- **Objective:** Synchronized OpenAPI schema and exposed headers; hardened RFC 9457 error mappings (`400`, `422`, `429`, `502`); exposed `Retry-After` in CORS middleware; documented `429`/`502` `ProblemDetails` across sources and sessions routers; ensured deterministic OpenAPI exports and created automated schema drift unit test; resolved stale `["teaching_sessions"]` TanStack Query cache on session retry in `TeachingStudio`.
- **Relevant files:**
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
- **Current branch:** main

## 5. Immediate Next Actions

1. Perform end-to-end user acceptance testing across the full product journey.
2. Prepare deployment configurations and production validation.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | All slices verified |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Confirmed |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 31/31 tests passed (`vitest run`) |
| Backend tests | Passed | 124/124 passed (`pytest` with 92% coverage, 0 skipped) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | `0006_knowledge_graph` applied to dev & test DBs with zero drift |
| Production build | Passed | Vite build completed cleanly |
