# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Slice 3 Complete — Ready for Slice 4 (Knowledge Graph)
- **Current milestone:** Slice 3: Judge Agent Evaluation, Rubric Scoring, XP/Level Progression & Cognitive Studio UI Overhaul Complete
- **Last updated:** 2026-11-13
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** Prepare and execute Slice 4: Knowledge Graph (`FR-008`, `FR-009`) with PostgreSQL + pgvector concept node/edge synthesis.

**Overall implementation state:** Slice 1, Slice 2, and Slice 3 are 100% complete and verified. Alembic migration `0005_evaluations_and_user_profiles.py` has been applied to both development (`starter`) and test (`starter_test`) PostgreSQL databases with zero drift. The backend implements the Principal Epistemic Judge Agent (`prompts.py`, `rubric_fallback.py`, `groq_client.py`), evaluating teaching dialogue against the hidden Ground-Truth Rubric via `POST /api/v1/sessions/{session_id}/evaluate` and awarding XP, tracking streaks, sessions completed, and advancing Student Level (`user_profiles`). The cross-module hidden rubric interface `get_rubric_for_judge` is strictly isolated to the Judge Agent and never exposed to the Student AI. The frontend underwent a comprehensive Cognitive Studio overhaul (`DESIGN.md`), featuring Google Fonts (Newsreader, Inter, JetBrains Mono), obsidian-slate grid canvas (`.bg-cognitive-grid`), Level/XP telemetry HUD pill in the sticky workspace header, editorial feed/reader with floating action bar, desktop two-column split layout for the Teaching Studio, real-time Socratic dialogue with Coral `#F43F5E` flagged jargon chips, and the high-impact `EvaluationScorecard` with 4 circular SVG gauges, mastery verdict banner, and qualitative breakdown. All 87 backend tests and 20 frontend Vitest tests pass with 0 skipped tests.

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
| Slice 4: Knowledge Graph (PostgreSQL + pgvector) | Pending | Scheduled next |
| Deployment validation | Pending | Not started |

## 4. Current Work

- **Active task:** Completed Slice 3 Task Contract.
- **Objective:** Delivered Judge Agent evaluation, rubric scoring, XP/level progression, Alembic migration `0005_evaluations_and_user_profiles.py`, Cognitive Studio UI overhaul across Auth, Reader, Studio, and Scorecard.
- **Relevant files:**
  - `backend/app/modules/sessions/models.py`
  - `backend/app/infrastructure/database/model_registry.py`
  - `backend/migrations/versions/0005_evaluations_and_user_profiles.py`
  - `backend/app/modules/sources/public.py`
  - `backend/app/modules/sources/service.py`
  - `backend/app/infrastructure/integrations/ai/prompts.py`
  - `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
  - `backend/app/infrastructure/integrations/ai/groq_client.py`
  - `backend/app/modules/sessions/schemas.py`
  - `backend/app/modules/sessions/service.py`
  - `backend/app/modules/sessions/router.py`
  - `backend/tests/unit/test_judge_ai.py`
  - `backend/tests/integration/test_sessions_api.py`
  - `frontend/index.html`
  - `frontend/src/styles.css`
  - `frontend/src/features/auth/auth-panel.tsx`
  - `frontend/src/features/sources/pages/sources-page.tsx`
  - `frontend/src/features/sources/components/curated-feed.tsx`
  - `frontend/src/features/sources/components/editorial-reader.tsx`
  - `frontend/src/features/sessions/api/sessions-api.ts`
  - `frontend/src/features/sessions/pages/teaching-studio.tsx`
  - `frontend/src/features/sessions/components/chat-dialogue.tsx`
  - `frontend/src/features/sessions/components/studio-input.tsx`
  - `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
  - `frontend/src/features/sessions/components/sessions.test.tsx`
  - `docs/PROGRESS.md`
- **Current branch:** main

## 5. Immediate Next Actions

1. Begin Slice 4: Create database migration for `concept_nodes` and `concept_edges` with pgvector extension.
2. Implement semantic edge synthesis upon session mastery (`overall_score >= 70`).
3. Build the interactive Knowledge Graph canvas visualization and HUD inspector in `frontend/src/features/graph/`.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | Proceed with Slice 4 |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Execute agreed architecture |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 20/20 tests passed (`vitest run`) |
| Backend tests | Passed | 87/87 passed (`pytest`) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | `0005_eval_user_profiles` applied to dev & test DBs with zero drift |
| Production build | Passed | Vite build completed cleanly |

## 9. Important Handoff Context

- Epistemic Isolation guarantee: `build_student_turn_prompt` sandboxes untrusted teacher input in `<teacher_explanation>` and never passes source markdown or rubric concepts to the Student AI.
- The hidden Ground-Truth Rubric will be needed in Slice 3 by the Judge Agent; an interface on `sources.public` (`get_rubric_for_judge`) should be added in Slice 3.
- All endpoints standardize errors as RFC 9457 Problem Details (`application/problem+json`).
