# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Slice 1 Complete — Ready for Slice 2 (Student AI & Voice Studio)
- **Current milestone:** Slice 1: Curated Feed, Ingestion & Cognitive Studio Reader Complete
- **Last updated:** 2026-11-10
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** Prepare and execute Slice 2: Epistemically Isolated Student AI (`FR-004`), naive Socratic questioning & jargon flagging (`FR-005`), and Groq Whisper voice audio turns (`FR-006`).

**Overall implementation state:** Slice 1 is 100% complete and verified. The starter's reference `projects` module has been completely decommissioned across backend and frontend (`ADR-011`). Alembic migration `0003_sources_and_rubrics.py` has been applied to both development and test PostgreSQL databases. The backend `sources` module implements the 5 pre-seeded Curated Articles (`curated_data.py`), Jina Reader URL ingestion (`jina_reader.py`), raw markdown fallback, and hidden Ground-Truth Rubric extraction via Groq HTTPX (`groq_client.py`). Strict per-user isolation (404 concealment) and rubric privacy (FR-003) are verified. The frontend implements the Cognitive Studio UI with Curated Feed, My Sources, Ingest Source panel, and Editorial Reader (with dark/light surface toggle). All 60 backend tests and 6 frontend Vitest tests pass with 0 skipped tests.

## 3. Completed Milestones

| Milestone | Status | Verification |
|---|---|---|
| Project-specific PRD (`FR-001` to `FR-010`, `AC-001` to `AC-010`) | Completed | Document review (`docs/PRD.md`) |
| Architecture review & ADRs (`ADR-011` to `ADR-014`) | Completed | Document review (`docs/DECISIONS.md`) |
| Product & Design context established | Completed | `.agents/context/PRODUCT.md`, `.agents/context/DESIGN.md` |
| Foundation Quality Gates | Completed | `python scripts/check.py` passed |
| Slice 1: Sources Ingestion, Curated Feed & Cognitive Studio Reader | Completed | `python scripts/check.py` passed (60 backend tests, 6 frontend tests, 0 skipped) |
| Slice 2: Epistemically Isolated Student AI & Voice Studio | Pending | Scheduled next |
| Slice 3: Judge Agent Evaluation & Scoring | Pending | Not started |
| Slice 4: Knowledge Graph (PostgreSQL + pgvector) | Pending | Not started |
| Deployment validation | Pending | Not started |

## 4. Current Work

- **Active task:** Completed Slice 1 Task Contract.
- **Objective:** Delivered source ingestion, curated feed, hidden rubric extraction, and editorial reader UI.
- **Relevant files:**
  - `backend/app/modules/sources/**`
  - `backend/app/infrastructure/integrations/**`
  - `backend/migrations/versions/0003_sources_and_rubrics.py`
  - `backend/tests/integration/test_sources_api.py`
  - `backend/tests/unit/test_integrations.py`
  - `frontend/src/features/sources/**`
  - `frontend/src/app/router.tsx`
  - `docs/PROGRESS.md`
- **Current branch:** main

## 5. Immediate Next Actions

1. Begin Slice 2: Create database migration for `teaching_sessions` and `session_turns`.
2. Implement backend `TeachingSessionService` orchestrating the epistemically isolated Student AI prompt.
3. Integrate Groq Whisper (`whisper-large-v3-turbo`) for `multipart/form-data` audio transcription.
4. Implement frontend Teaching Studio interface with real-time dialogue and voice recording.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | Proceed with Slice 2 |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Execute agreed architecture |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 6/6 tests passed (`vitest run`) |
| Backend tests | Passed | 60/60 passed with 90% coverage (`pytest`) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | `0003_sources_and_rubrics` applied to dev & test DBs |
| Production build | Passed | Vite build completed cleanly in 3.90s |

## 9. Important Handoff Context

- Epistemic isolation must be maintained in Slice 2: the Student AI's system prompt must NEVER receive the source text or the hidden rubric.
- Rubric extraction occurs only on ingestion; the rubric is retrieved strictly by the Judge Agent in Slice 3.
- All API contracts must return Problem Details for RFC 9457 error normalization.
