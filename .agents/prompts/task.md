# Task Contract: Deep Code Audit Fixes — Concurrency, Mastery High-Water Mark, SSRF Guards & Cache Invalidation

## Goal
Resolve 8 production-readiness defects uncovered during deep code review:
1. **Prevent Mastery Regression (`knowledge_graph/`):** Once a `ConceptNode` achieves `status == "mastered"`, subsequent lower-scoring practice sessions on the same source must never downgrade `status` to `"partial"`/`"misconception"` or reduce `mastery_score` (preserve `max(existing.mastery_score, mastery_score)`).
2. **True Zero-Transaction Window During Groq I/O (`sessions/service.py` & `knowledge_graph/service.py`):** Close the SQLAlchemy `autobegin` read transaction (`await self.session.commit()`) after pure `SELECT` queries so `self.session.in_transaction()` is `False` while awaiting external Groq HTTP calls.
3. **Concurrency-Safe Seeding & Profile Initialization (`sources/service.py` & `sessions/service.py`):** Prevent race-condition `IntegrityError` (HTTP 500) when parallel requests trigger `ensure_curated_sources_seeded` or `get_user_profile` simultaneously.
4. **Fix Subgraph Edge Query in `get_edges_for_node` (`knowledge_graph/repository.py`):** Filter `ConceptEdge` where both `source_node_id` and `target_node_id` are in the recursive CTE `connected_ids` set so `max_depth >= 2` returns multi-hop subgraph edges.
5. **SSRF Private/Loopback Host Guard (`jina_reader.py`):** Reject `localhost`, loopback (`127.0.0.1`, `::1`), link-local (`169.254.x.x`), and private IP literals in `JinaReaderClient.fetch` with HTTP `422`.
6. **Fix Historical Scorecard Level Bug & Stale Query Cache (`frontend/`):** Pass live `userProfile` into `TeachingStudio` (replacing hardcoded `student_level: 1, xp: 0` on completed sessions) and invalidate `["knowledge_graph"]` and `["teaching_sessions"]` queries upon session creation/evaluation.
7. **Align `docs/PRD.md` & `docs/PROGRESS.md`:** Synchronize `PRD.md` (§1, §13) with `ADR-014` (`JSONB` L2-normalized feature vectors + Recursive CTEs).

## Acceptance Checks
- Mastering a source (`score >= 70`) and then evaluating a second session on the same source with a low score (`score < 70`) keeps the `ConceptNode` at `status == "mastered"`, preserves the highest `mastery_score`, and keeps `user_profile.concepts_mastered == 1`.
- `KnowledgeGraphRepository.get_edges_for_node(node_a.id, owner, max_depth=2)` returns both `A -> B` and `B -> C` edges.
- `JinaReaderClient.fetch` rejects `http://localhost/admin`, `http://127.0.0.1:8000`, and `http://169.254.169.254/latest/meta-data/` with `status_code == 422`.
- Viewing a completed session in `TeachingStudio` displays the user's actual `student_level` and `xp` when `userProfile` is provided.
- Evaluating a session in `SourcesPage` invalidates `["user_profile"]`, `["knowledge_graph"]`, and `["teaching_sessions"]` in TanStack Query.
- `python scripts/check.py` passes all 8 steps with 0 errors and 0 skipped tests.

## Files Allowed to Change
- `docs/PRD.md`
- `docs/PROGRESS.md`
- `backend/app/core/config.py`
- `backend/app/infrastructure/integrations/jina_reader.py`
- `backend/app/modules/sources/service.py`
- `backend/app/modules/sessions/service.py`
- `backend/app/modules/knowledge_graph/repository.py`
- `backend/app/modules/knowledge_graph/service.py`
- `backend/tests/unit/test_integrations.py`
- `backend/tests/integration/test_knowledge_graph_api.py`
- `backend/tests/integration/test_sessions_api.py`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/sessions.test.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/**`
- `scripts/check.py`

## Out of Scope
- Adding new Python or npm dependencies.

## Verify With
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)