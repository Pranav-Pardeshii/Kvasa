# Task Contract: Slice 3 — Judge Agent Evaluation, XP/Level Progression & Cognitive Studio UI Overhaul

## Goal
1. Implement **Slice 3 (`FR-007`, `AC-007`, `AC-010`)**: Independent Judge Agent evaluation of Teaching Sessions against the hidden Ground-Truth Rubric (`accuracy_score`, `clarity_score`, `jargon_simplicity_score`, `completeness_score`, `overall_score`, `covered_points`, `missed_points`, `feedback_summary`), plus `UserProfile` XP and `student_level` progression.
2. Execute a **complete Cognitive Studio UI Overhaul** across `index.html`, `styles.css`, `auth`, `sources`, and `sessions` so the interface faithfully implements every specification in `.agents/context/DESIGN.md` (Google Fonts `Newsreader` + `Inter` + `JetBrains Mono`, 24px coordinate dot-grid canvas, two-column split Teaching Studio, sticky bottom Reader bar, Top-Right XP/Level HUD pill, and the 4-gauge Judge Evaluation Scorecard).

## Acceptance Checks
- **AC-007 (Judge Evaluation & Progression):**
  - `POST /api/v1/sessions/{session_id}/evaluate` evaluates a session that has at least 1 user turn (`role == "user"`). Returns HTTP `400 Bad Request` (`application/problem+json`) if 0 user turns exist.
  - Idempotent: if the session is already `"completed"`, returns the existing evaluation without double-awarding XP.
  - Accesses the hidden `Rubric` exclusively via `app.modules.sources.public.get_rubric_for_judge(session, source_id, caller_subject)`, preserving strict module boundaries and keeping the rubric hidden from the client and Student AI during active teaching (`FR-003`).
  - Runs `GroqClient.evaluate_session` **outside** the open DB transaction (`docs/DATABASE.md` §5), with a deterministic offline fallback (`evaluate_fallback_session`) when `APP_GROQ_API_KEY` is unset.
  - Persists all 4 sub-scores, `overall_score`, `covered_points`, `missed_points`, `feedback_summary`, and `xp_awarded` on `TeachingSession`, transitions `status` to `"completed"`, and updates `UserProfile` (`xp`, `student_level`, `streak_days`).
  - `GET /api/v1/sessions/profile` returns the authenticated user's `UserProfileResponse` (`xp`, `student_level`, `streak_days`, `xp_to_next_level`, `sessions_completed`, `concepts_mastered`).
- **AC-010 (Per-User Isolation):**
  - Cross-user attempts to evaluate or read another user's session return HTTP `404 Not Found` (`application/problem+json`).
- **Cognitive Studio UI Overhaul (`.agents/context/DESIGN.md` Compliance):**
  - Load `Newsreader`, `Inter`, and `JetBrains Mono` in `frontend/index.html` and map all tokens in `frontend/src/styles.css` (`@theme`). Purge all legacy light-mode green starter CSS (`#f7f7f5`, `#314f3b`, `.project-card`, etc.).
  - Render the top-right **Student Level & XP HUD Pill** (`Zap` icon, `#F59E0B` text, `TrendingUp` level badge) in the workspace header.
  - Upgrade **Teaching Studio** (`Section 4.3`) to a desktop **two-column split layout** (Left: Source summary, extracted markdown section outline, and live session telemetry; Right: Socratic dialogue with `GraduationCap` Student badge, `bg-[#3B82F6]/10 border border-[#3B82F6]/40` user turns, `[Flagged Jargon: "term"]` Coral chips, and a persistent top-right `"Evaluate Session"` button with `Scale` icon).
  - Upgrade **Editorial Reader** (`Section 4.2`) with a **Sticky Bottom Floating Action Bar** containing the `"Teach this Concept"` CTA and reading surface controls.
  - Implement **Judge Evaluation Scorecard** (`Section 4.4`) with Mastery Banner (`overall_score >= 70` Emerald `CheckCircle2` **"Mastery Achieved! Added to Knowledge Graph"** vs `< 70` Amber `AlertCircle` **"Needs Refinement"**), 4 circular SVG/progress gauges (`Accuracy`, `Clarity`, `Simplicity`, `Completeness`), Covered Points (`CheckCircle2`) vs Missed Opportunities (`XCircle`), and `feedback_summary`.

## Files Allowed to Change
- `backend/migrations/versions/0005_evaluations_and_user_profiles.py`
- `backend/app/infrastructure/database/model_registry.py`
- `backend/app/infrastructure/integrations/ai/prompts.py`
- `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
- `backend/app/infrastructure/integrations/ai/groq_client.py`
- `backend/app/modules/sources/public.py`
- `backend/app/modules/sources/service.py`
- `backend/app/modules/sessions/models.py`
- `backend/app/modules/sessions/schemas.py`
- `backend/app/modules/sessions/repository.py`
- `backend/app/modules/sessions/service.py`
- `backend/app/modules/sessions/router.py`
- `backend/tests/unit/test_judge_ai.py`
- `backend/tests/integration/test_sessions_api.py`
- `frontend/index.html`
- `frontend/src/styles.css`
- `frontend/src/features/auth/auth-panel.tsx`
- `frontend/src/features/sources/**`
- `frontend/src/features/sessions/**`
- `docs/PROGRESS.md`

## Files Forbidden to Change
- `backend/app/infrastructure/auth/supabase.py`
- `backend/app/core/exceptions.py`
- `backend/app/core/middleware.py`
- `backend/migrations/versions/0001_initial.py`
- `backend/migrations/versions/0002_projects.py`
- `backend/migrations/versions/0003_sources_and_rubrics.py`
- `backend/migrations/versions/0004_teaching_sessions_and_turns.py`
- `scripts/check.py`

## Out of Scope
- Slice 4 Knowledge Graph (`concept_nodes`, `concept_edges`, `pgvector` embeddings) — scheduled for Slice 4.
- Adding unapproved npm or Python dependencies.

## Verify With
- `uv run --locked alembic upgrade head` (against both dev and test databases)
- `uv run --locked alembic check`
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)
- Browser inspection & `npx impeccable detect` at `1440x900` and `390x844`