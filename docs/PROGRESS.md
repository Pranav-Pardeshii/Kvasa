# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Slice 2 Complete — Ready for Slice 3 (Judge Agent Evaluation & Scoring)
- **Current milestone:** Slice 2: Epistemically Isolated Student AI & Voice Studio Complete
- **Last updated:** 2026-11-10
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** Prepare and execute Slice 3: Judge Agent Evaluation & Scoring (`FR-007`), scoring teaching sessions against the hidden Ground-Truth Rubric, updating user XP, and advancing Student Level.

**Overall implementation state:** Slice 1 and Slice 2 are 100% complete and verified. Alembic migration `0004_teaching_sessions_and_turns.py` has been applied to both development (`starter`) and test (`starter_test`) PostgreSQL databases. The backend `sessions` module implements session creation, turn submission, and audio upload transcription via Groq Whisper (`whisper-large-v3-turbo`). Strict Epistemic Isolation (`FR-004`) is strictly enforced: the Student AI prompt receives only `source_title`, `domain`, `target_jargon` inside `<jargon_watchlist>`, and teacher explanations inside `<teacher_explanation>`. Cross-module access respects architectural boundaries using `app.modules.sources.public` without leaking full article markdown or hidden rubric concepts. The frontend implements the Cognitive Studio Teaching Studio (`features/sessions/`) featuring the 4-stage Student Brain Meter, real-time Socratic dialogue with Coral `#F43F5E` jargon detection chips, and a dual Text / Push-to-Talk voice input studio. All 76 backend tests and 15 frontend Vitest tests pass with 0 skipped tests.

## 3. Completed Milestones

| Milestone | Status | Verification |
|---|---|---|
| Project-specific PRD (`FR-001` to `FR-010`, `AC-001` to `AC-010`) | Completed | Document review (`docs/PRD.md`) |
| Architecture review & ADRs (`ADR-011` to `ADR-014`) | Completed | Document review (`docs/DECISIONS.md`) |
| Product & Design context established | Completed | `.agents/context/PRODUCT.md`, `.agents/context/DESIGN.md` |
| Foundation Quality Gates | Completed | `python scripts/check.py` passed |
| Slice 1: Sources Ingestion, Curated Feed & Cognitive Studio Reader | Completed | `python scripts/check.py` passed (60 backend tests, 6 frontend tests, 0 skipped) |
| Slice 2: Epistemically Isolated Student AI & Voice Studio | Completed | `python scripts/check.py` passed (76 backend tests, 15 frontend tests, 0 skipped, 90% coverage) |
| Slice 3: Judge Agent Evaluation & Scoring | Pending | Scheduled next |
| Slice 4: Knowledge Graph (PostgreSQL + pgvector) | Pending | Not started |
| Deployment validation | Pending | Not started |

## 4. Current Work

- **Active task:** Completed Slice 2 Task Contract.
- **Objective:** Delivered epistemically isolated Student AI prompt engineering, Groq Whisper voice integration, session persistence, Socratic moves (jargon callout, mechanism probing, edge-case questions), and Cognitive Studio Teaching Studio frontend.
- **Relevant files:**
  - `backend/app/infrastructure/integrations/ai/prompts.py`
  - `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
  - `backend/app/infrastructure/integrations/ai/groq_client.py`
  - `backend/migrations/versions/0004_teaching_sessions_and_turns.py`
  - `backend/app/modules/sessions/**`
  - `backend/app/modules/sources/public.py`
  - `backend/tests/unit/test_student_ai.py`
  - `backend/tests/integration/test_sessions_api.py`
  - `frontend/src/features/sessions/**`
  - `frontend/src/features/sources/pages/sources-page.tsx`
  - `docs/PROGRESS.md`
- **Current branch:** main

## 5. Immediate Next Actions

1. Begin Slice 3: Create database migration for `evaluations` and user XP / level tracking.
2. Implement hidden Ground-Truth Rubric retrieval via `sources.public` exclusively by the Judge Agent.
3. Design and implement `JUDGE_SYSTEM_PROMPT` and evaluation extraction in `backend/app/infrastructure/integrations/ai/`.
4. Implement `POST /api/v1/sessions/{session_id}/evaluate` scoring explanations across accuracy, clarity, jargon simplicity, and completeness.
5. Build the Cognitive Studio Evaluation Scorecard and XP progress UI in `frontend/src/features/evaluations/`.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | Proceed with Slice 3 |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Execute agreed architecture |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 15/15 tests passed (`vitest run`) |
| Backend tests | Passed | 76/76 passed with 90% coverage (`pytest`) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | `0004_teaching_sessions_and_turns` applied to dev & test DBs |
| Production build | Passed | Vite build completed cleanly in 5.28s |

## 9. Important Handoff Context

- Epistemic Isolation guarantee: `build_student_turn_prompt` sandboxes untrusted teacher input in `<teacher_explanation>` and never passes source markdown or rubric concepts to the Student AI.
- The hidden Ground-Truth Rubric will be needed in Slice 3 by the Judge Agent; an interface on `sources.public` (`get_rubric_for_judge`) should be added in Slice 3.
- All endpoints standardize errors as RFC 9457 Problem Details (`application/problem+json`).
