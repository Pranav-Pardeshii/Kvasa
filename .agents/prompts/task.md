# Task Contract: Phase 3 — Evaluation Concurrency Locking, Unified Frontend API Client, UI Token Completion & Production Readiness

## Goal
1. **Fix the Evaluation Race Condition (`FR-007`, `PRD.md` §11.2):** Enforce the `[active] -> [evaluating] -> [completed]` state machine in `SessionService.evaluate_session` using an atomic conditional state transition before invoking external Groq LLM calls, preventing concurrent requests from double-awarding XP. If Groq fails, revert `status` back to `"active"` so the user can retry.
2. **Unify Frontend API Client & Respect `VITE_API_BASE_URL`:** Extract the triplicated `request<T>` helper from `sources-api.ts`, `sessions-api.ts`, and `graph-api.ts` into `frontend/src/lib/api/client.ts`, honoring `import.meta.env.VITE_API_BASE_URL` (defaulting to `"/api/v1"`).
3. **Fix Stale `userProfile` & Session State in `TeachingStudio`:** Ensure `TeachingStudio` syncs state when `initialSession.id` changes and always supplies live `userProfile` telemetry to `EvaluationScorecard`.
4. **Complete Cognitive Studio UI Alignment:** Update `my-sources.tsx`, `source-ingest-form.tsx`, `student-brain-meter.tsx`, and `sources-page.tsx` navigation tabs to use the Cognitive Studio palette (`#0B0F17`, `#111827`, `#1F2937`, `#374151`, `font-serif`, `font-mono`) and technical Lucide icons instead of leftover `slate-800` / `Sparkles` starter classes.
5. **Production Readiness & Full-Journey E2E Test:** Add `backend/Dockerfile` and `.dockerignore` (per `docs/ARCHITECTURE.md` §4.1 & §12) and a comprehensive full-journey integration test (`backend/tests/integration/test_full_journey_e2e.py`) verifying all 5 user journeys end-to-end.

## Acceptance Checks
- **Atomic Evaluation State Machine (`PRD.md` §11.2):**
  - Calling `POST /api/v1/sessions/{session_id}/evaluate` on a session whose `status == "evaluating"` returns HTTP `409 Conflict` (`application/problem+json`, `code: "resource_conflict"`).
  - Active sessions atomically transition `active -> evaluating` via `SessionRepository.try_begin_evaluation` before calling Groq.
  - If `GroqClient` raises `GroqServiceError` during evaluation, `status` is reset to `"active"` and committed before returning HTTP `503`/`502`.
- **Unified Frontend HTTP Client (`frontend/src/lib/api/client.ts`):**
  - `sources-api.ts`, `sessions-api.ts`, and `graph-api.ts` delegate all HTTP calls to `apiRequest<T>` in `frontend/src/lib/api/client.ts`.
  - `client.ts` normalizes `VITE_API_BASE_URL` (defaulting to `"/api/v1"`).
- **UI & State Consistency:**
  - `TeachingStudio` merges updated `userProfile` props into completed session evaluations so Student Level and XP are never stuck on fallback defaults.
  - `my-sources.tsx`, `source-ingest-form.tsx`, `student-brain-meter.tsx`, and `sources-page.tsx` match the Cognitive Studio design system while preserving all accessible labels and roles.
- **Full-Journey Verification & Containerization:**
  - `backend/tests/integration/test_full_journey_e2e.py` exercises Journey 1 through Journey 5 (Curated Feed -> Custom Source Ingestion -> Text & Voice Teaching Turns -> Judge Evaluation -> Knowledge Graph Node/Edge Synthesis & Filtering -> Tenant Isolation).
  - `backend/Dockerfile` and `.dockerignore` follow multi-stage Python 3.13 + `uv --locked` best practices with a non-root runtime user.
  - `frontend/openapi/openapi.json` is regenerated if any route metadata changed (`409` documented on sessions).

## Files Allowed to Change
- `.agents/prompts/task.md`
- `.dockerignore`
- `backend/Dockerfile`
- `backend/app/modules/sessions/repository.py`
- `backend/app/modules/sessions/router.py`
- `backend/app/modules/sessions/service.py`
- `backend/tests/integration/test_sessions_api.py`
- `backend/tests/integration/test_full_journey_e2e.py`
- `frontend/openapi/openapi.json`
- `frontend/src/lib/api/client.ts`
- `frontend/src/lib/api/client.test.ts`
- `frontend/src/features/sources/api/sources-api.ts`
- `frontend/src/features/sessions/api/sessions-api.ts`
- `frontend/src/features/knowledge-graph/api/graph-api.ts`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/student-brain-meter.tsx`
- `frontend/src/features/sources/components/my-sources.tsx`
- `frontend/src/features/sources/components/source-ingest-form.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`
- `docs/PROGRESS.md`
- `README.md`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/**`
- `scripts/check.py`

## Out of Scope
- Adding any new third-party Python or npm dependencies.

## Verify With
- `uv run --locked python scripts/export_openapi.py`
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)