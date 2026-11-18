# Task Contract: Phase 5A — Path B Backend Pillar-Based Incremental Mastery, Anti-Loop Student AI & Evaluation Concurrency Fix

## Goal
Implement Path B on the backend: (1) prevent Student AI infinite questioning loops and Voice STT jargon false positives, (2) track silent `X / N` rubric pillar coverage concurrently per turn without leaking unmastered rubric items, (3) persist incremental `mastered_pillar_indices` across sessions so partial concepts can be finished across multiple sessions without XP farming, and (4) fix the `SessionService.evaluate_session` rollback and Step 3 stuck-`"evaluating"` concurrency bugs.

## Acceptance checks
1. `docs/PRD.md` (`FR-004`, `FR-007`, `FR-008`, `AC-004`, `AC-007`, `AC-008`), `docs/DECISIONS.md` (`ADR-015`), and `README.md` (auth requirement on `/sources/curated`) are updated and internally consistent.
2. Alembic migration `0007_pillar_mastery` adds `covered_pillar_indices`, `total_pillars`, and `pillar_verdicts` to `teaching_sessions`, and `mastered_pillar_indices` and `total_pillars` to `concept_nodes`; `alembic upgrade head` and `alembic check` pass with zero drift on `starter_test`.
3. `STUDENT_SYSTEM_PROMPT` enforces anti-repetition (never re-ask already-explained mechanisms), voice STT phonetic-typo tolerance when `input_mode == "voice"`, and finite closure after 3-4 substantive plain-language turns.
4. `submit_turn` runs `generate_student_turn` and `check_pillar_progress` concurrently via `asyncio.gather()` outside DB transactions and returns `covered_pillars_count` and `total_pillars` on `TurnExchangeResponse` and `SessionDetailResponse` without ever exposing unmastered rubric text to the Student AI or client.
5. `evaluate_session` returns per-pillar verdicts (`mastered` / `partial` / `missed`), merges `mastered_pillar_indices` onto `ConceptNode` using high-water union (marking `mastered` when all `N/N` pillars are mastered), awards XP only for newly mastered pillars + completion bonus, and cleanly rolls back `self.session` before resetting `status = "active"` if any Step 2 or Step 3 error occurs.
6. `frontend/openapi/openapi.json` is regenerated via `backend/scripts/export_openapi.py` and `python scripts/check.py` passes with 0 errors and 0 skipped tests.

## Files allowed to change
- `docs/PRD.md`
- `docs/DECISIONS.md`
- `docs/PROGRESS.md`
- `README.md`
- `backend/app/infrastructure/integrations/ai/prompts.py`
- `backend/app/infrastructure/integrations/ai/groq_client.py`
- `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
- `backend/app/modules/sources/public.py`
- `backend/app/modules/sources/service.py`
- `backend/app/modules/sessions/models.py`
- `backend/app/modules/sessions/schemas.py`
- `backend/app/modules/sessions/repository.py`
- `backend/app/modules/sessions/service.py`
- `backend/app/modules/knowledge_graph/models.py`
- `backend/app/modules/knowledge_graph/domain.py`
- `backend/app/modules/knowledge_graph/public.py`
- `backend/app/modules/knowledge_graph/repository.py`
- `backend/app/modules/knowledge_graph/service.py`
- `backend/app/modules/knowledge_graph/schemas.py`
- `backend/migrations/versions/0007_pillar_mastery.py`
- `backend/tests/**`
- `frontend/openapi/openapi.json`

## Files forbidden
- `frontend/src/**`
- `frontend/index.html`
- `frontend/package.json`
- `backend/migrations/versions/0001_*.py` through `0006_*.py`

## Out of scope
- Frontend React UI changes (deferred to Phase 5B).
- Generating `openapi-typescript` client code (deferred to dedicated contract-sync task).

## Verify with
- `uv run --locked alembic upgrade head` and `uv run --locked alembic check` against `starter_test`
- `python scripts/check.py`