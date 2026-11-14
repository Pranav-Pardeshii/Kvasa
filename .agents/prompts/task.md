# Task Contract: Production Hardening, Transaction Safety, Recursive CTE Graph Traversal & Session History UI

## Goal
Execute a comprehensive production-hardening pass across backend, frontend, and documentation:
1. **Fix DB Transaction Boundaries During LLM Calls (`docs/DATABASE.md` §5):** Ensure `SessionService.evaluate_session` executes all external Groq LLM calls (`evaluate_session` and `synthesize_graph_connections`) *before* staging any `INSERT`/`UPDATE` mutations on `teaching_sessions`, `user_profiles`, `concept_nodes`, or `concept_edges`.
2. **Fix `concepts_mastered` Inflation & `streak_days` Calculation:** Keep `UserProfile.concepts_mastered` strictly synchronized with the actual count of the user's `mastered` `ConceptNode` records in PostgreSQL (preventing duplicate increments when re-teaching the same source), and update `streak_days` based on last session completion date.
3. **Implement PostgreSQL Recursive CTE Traversal (`ADR-014`):** Use a genuine recursive CTE (`WITH RECURSIVE`) in `KnowledgeGraphRepository` for multi-hop neighborhood edge discovery, and align `ADR-014` in `docs/DECISIONS.md` with the hybrid `JSONB` vector + LLM semantic synthesis architecture.
4. **Code Hygiene & Security:** Remove the duplicate `prior_section` block in `prompts.py`, enforce `http`/`https` scheme validation in `JinaReaderClient.fetch`, and delete dead starter file `frontend/src/features/home/pages/home-page.tsx`.
5. **Session History & Resume/Review UI:** Wire the existing `GET /api/v1/sessions` and `GET /api/v1/sessions/{id}` endpoints into the frontend workspace so users can resume active sessions and inspect completed session scorecards/transcripts.
6. **Documentation Sync:** Update `README.md` and `docs/CAPABILITIES.md` to remove stale `/api/v1/projects` references and document Kvasa's actual modules and APIs.

## Acceptance Checks
- Re-evaluating or completing multiple sessions on the **same** source with `overall_score >= 70` keeps `user_profile.concepts_mastered` equal to `graph.stats.mastered_count` (no inflation).
- In `SessionService.evaluate_session`, if `groq_client.synthesize_graph_connections` fails or times out, it falls back gracefully or errors *before* leaving uncommitted locks on `teaching_sessions` and `user_profiles`.
- `KnowledgeGraphRepository` uses a SQLAlchemy recursive CTE (`cte(recursive=True)`) for connected subgraph/edge lookup.
- `JinaReaderClient.fetch("ftp://example.com/file")` or `"javascript:alert(1)"` raises `JinaReaderError` with `status_code=422`.
- Frontend includes a `"Session History"` tab/view allowing users to resume `"active"` sessions and view the `EvaluationScorecard` of `"completed"` sessions.
- `frontend/src/features/home/pages/home-page.tsx` is deleted, and `README.md` / `docs/CAPABILITIES.md` / `docs/DECISIONS.md` contain zero references to the removed `projects` feature.
- `python scripts/check.py` passes all 8 steps with 0 errors and 0 skipped tests.

## Files Allowed to Change
- `README.md`
- `docs/CAPABILITIES.md`
- `docs/DECISIONS.md`
- `docs/PROGRESS.md`
- `backend/app/infrastructure/integrations/ai/prompts.py`
- `backend/app/infrastructure/integrations/jina_reader.py`
- `backend/app/modules/knowledge_graph/public.py`
- `backend/app/modules/knowledge_graph/repository.py`
- `backend/app/modules/knowledge_graph/service.py`
- `backend/app/modules/sessions/schemas.py`
- `backend/app/modules/sessions/service.py`
- `backend/tests/unit/test_integrations.py`
- `backend/tests/integration/test_knowledge_graph_api.py`
- `backend/tests/integration/test_sessions_api.py`
- `frontend/src/features/home/pages/home-page.tsx` (DELETE)
- `frontend/src/features/sessions/api/sessions-api.ts`
- `frontend/src/features/sessions/components/session-history.tsx` (NEW)
- `frontend/src/features/sessions/components/sessions.test.tsx`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/**`
- `scripts/check.py`

## Out of Scope
- Adding new Python or npm dependencies.
- Modifying existing Alembic migrations.

## Verify With
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)