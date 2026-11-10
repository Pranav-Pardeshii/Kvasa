# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Planning & Specification Complete — Ready for Implementation
- **Current milestone:** PRD & Architectural Alignment Complete
- **Last updated:** 2026-11-10
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** Execute Slice 1 implementation: decommission reference `projects` module and establish core Kvasa domain entities (sources, rubrics, teaching sessions, session turns, concept nodes, concept edges, user profiles).

**Overall implementation state:** The foundational starter codebase is fully healthy and verified (`scripts/check.py` passing with 0 failures). The authoritative project PRD (`docs/PRD.md`), architectural decisions (`ADR-011` through `ADR-014` in `docs/DECISIONS.md`), product context (`.agents/context/PRODUCT.md`), and Cognitive Studio visual system (`.agents/context/DESIGN.md`) are established.

## 3. Completed Milestones

| Milestone | Status | Verification |
|---|---|---|
| Project-specific PRD (`FR-001` to `FR-010`, `AC-001` to `AC-010`) | Completed | Document review (`docs/PRD.md`) |
| Architecture review & ADRs (`ADR-011` to `ADR-014`) | Completed | Document review (`docs/DECISIONS.md`) |
| Product & Design context established | Completed | `.agents/context/PRODUCT.md`, `.agents/context/DESIGN.md` |
| Foundation Quality Gates | Completed | `python scripts/check.py` passed (0 errors, 55 backend tests, 3 frontend tests) |
| Slice 1: Backend Domain Models & Projects Decommissioning | Pending | Scheduled next |
| Slice 2: Curated Feed & Ingestion Pipeline | Pending | Not started |
| Slice 3: Epistemically Isolated Student AI & Voice Studio | Pending | Not started |
| Slice 4: Judge Agent Evaluation & Scoring | Pending | Not started |
| Slice 5: Knowledge Graph (PostgreSQL + pgvector) | Pending | Not started |
| Deployment validation | Pending | Not started |

## 4. Current Work

- **Active task:** Completed Task Contract: PRD, ADRs, Product/Design Context, and Progress handoff.
- **Objective:** Establish the complete project definition and technical consensus before writing feature code.
- **Relevant files:**
  - `docs/PRD.md`
  - `docs/DECISIONS.md`
  - `.agents/context/PRODUCT.md`
  - `.agents/context/DESIGN.md`
  - `docs/PROGRESS.md`
  - `.agents/prompts/task.md`
- **Current branch:** main

## 5. Immediate Next Actions

1. Begin Slice 1: Decommission the example `projects` module from `backend/app/modules/projects/`, `backend/tests/integration/test_projects_api.py`, and `frontend/src/features/projects/`.
2. Generate new Alembic migrations establishing the Kvasa database schema (`sources`, `rubrics`, `teaching_sessions`, `session_turns`, `concept_nodes`, `concept_edges`, `user_profiles`) with `pgvector` extension.
3. Implement `GroqClient` for LLM inference (`llama-3.3-70b-versatile`) and speech-to-text (`whisper-large-v3-turbo`) via asynchronous HTTPX.
4. Implement `SourceIngestionService` supporting Jina Reader (`https://r.jina.ai/<url>`) and raw Markdown fallback.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | Proceed with Slice 1 |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Execute agreed architecture |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 3/3 tests passed (`vitest run`) |
| Backend tests | Passed | 55/55 passed with 96% coverage (`pytest`) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | Baseline starter migration valid |
| Production build | Passed | Vite build completed cleanly |

## 9. Important Handoff Context

- The starter's `docs/DESIGN.md` remains project-agnostic per instructions; the project-specific visual system is in `.agents/context/DESIGN.md`.
- Epistemic isolation between Student AI and Judge Agent is a strict product boundary: the Student AI must never receive the source markdown or the ground-truth rubric.
- All per-user data must be isolated by `owner_subject` matching `sub` from the verified Supabase JWT; unauthorized cross-user access must return HTTP 404 (concealment).
