# Task Contract: Slice 4 — Personal Knowledge Graph, Semantic Edge Synthesis & Interactive Graph Canvas

## Goal
Implement **Slice 4 (`FR-004`, `FR-008`, `FR-009`, `AC-004`, `AC-008`, `AC-009`, `AC-010`)**:
1. Create the `knowledge_graph` module (`concept_nodes` and `concept_edges` tables via Alembic migration `0006_knowledge_graph.py`).
2. Automatically synthesize or update `ConceptNode` (`mastered`, `partial`, `misconception`) upon session evaluation (`POST /api/v1/sessions/{session_id}/evaluate`), compute normalized semantic vectors + cosine similarity against existing user nodes, and synthesize semantic `ConceptEdge` relationships (`relation_type`, `explanation`, `weight`) via Groq when `overall_score >= 70`.
3. Ground the Student AI (`FR-004`, `AC-004`) with the user's previously mastered concept node names/summaries via `app.modules.knowledge_graph.public` while preserving strict epistemic isolation from the current article's text and hidden rubric.
4. Build the interactive **Cognitive Studio Knowledge Graph Canvas** (`frontend/src/features/knowledge-graph/`) with SVG bezier edges, radial glowing status nodes (`#10B981` mastered, `#F59E0B` partial, `#F43F5E` misconception), zoom/pan/drag controls, domain & status HUD filters, and the **Node & Edge Relationship Inspector** slide-over panel.

## Acceptance Checks
- **AC-008 (Concept Node & Semantic Edge Synthesis on Evaluation):**
  - Evaluating a session (`POST /api/v1/sessions/{session_id}/evaluate`) automatically upserts a user-owned `ConceptNode` for the source concept:
    - `overall_score >= 70` -> `status = "mastered"`
    - `overall_score < 70` -> `status = "misconception"` (if `accuracy_score < 50`) else `status = "partial"`
  - Computes a deterministic normalized semantic embedding vector (`list[float]`) for the node and calculates cosine similarity against the user's existing `ConceptNode` records.
  - When `overall_score >= 70` and related nodes exist above the similarity threshold (or via Groq semantic synthesis), creates/updates `ConceptEdge` records (`source_node_id`, `target_node_id`, `relation_type`, `explanation`, `weight`).
- **AC-004 (Prior Mastered Concept Grounding in Student AI):**
  - During `submit_turn`, `SessionService` fetches up to 5 previously `mastered` concept names for the user via `knowledge_graph.public.list_mastered_concepts_for_owner` and passes them as prior student memory (`<prior_mastered_concepts>`) without leaking the current source's markdown or hidden rubric.
- **AC-009 (Interactive Knowledge Graph API & UI):**
  - `GET /api/v1/graph` (supports `?status=` and `?domain=` query filters) returns `KnowledgeGraphResponse` containing `nodes`, `edges`, `stats` (`total_nodes`, `mastered_count`, `partial_count`, `misconception_count`, `total_edges`), and `user_profile` (`xp`, `student_level`, `streak_days`, `xp_to_next_level`).
  - `GET /api/v1/graph/nodes/{node_id}` returns `ConceptNodeDetailResponse` with connected edges and `last_session_id`.
  - Frontend adds the `"Knowledge Graph"` tab in the main workspace (`Network` icon) and renders the interactive SVG/Canvas Knowledge Graph with pan/zoom, node dragging, status/domain HUD filters, Node Inspector, and Relationship Edge Inspector (`DESIGN.md` §4.1).
- **AC-010 (Strict Per-User Isolation):**
  - Users can only view or link their own `concept_nodes` and `concept_edges`. Requesting another user's node ID returns HTTP `404 Not Found` (`application/problem+json`).

## Files Allowed to Change
- `backend/migrations/versions/0006_knowledge_graph.py`
- `backend/app/infrastructure/database/model_registry.py`
- `backend/app/infrastructure/integrations/ai/prompts.py`
- `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
- `backend/app/infrastructure/integrations/ai/groq_client.py`
- `backend/app/modules/knowledge_graph/**`
- `backend/app/modules/sessions/service.py`
- `backend/app/api/v1/router.py`
- `backend/tests/conftest.py`
- `backend/tests/unit/test_knowledge_graph.py`
- `backend/tests/integration/test_knowledge_graph_api.py`
- `backend/tests/integration/test_sessions_api.py`
- `frontend/src/features/knowledge-graph/**`
- `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`
- `docs/PROGRESS.md`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/versions/0001_initial.py`
- `backend/migrations/versions/0002_projects.py`
- `backend/migrations/versions/0003_sources_and_rubrics.py`
- `backend/migrations/versions/0004_teaching_sessions_and_turns.py`
- `backend/migrations/versions/0005_evaluations_and_user_profiles.py`
- `scripts/check.py`

## Out of Scope
- Adding unapproved third-party Python or npm packages (implement the interactive graph using React 19 + native SVG/HTML5 Canvas + Tailwind CSS + `lucide-react` so bundle size stays lean and zero dependency approval is needed).

## Verify With
- `uv run --locked alembic upgrade head` (against both `starter` and `starter_test` databases)
- `uv run --locked alembic check`
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)