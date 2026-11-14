# Project Progress & Handoff

**Purpose:** Maintain a concise, factual snapshot of the current project state so that coding agents can resume work across sessions without reconstructing the entire development history.

> This document is a living project handoff, not a chronological implementation diary. Update it when meaningful milestones are completed, when the current task changes, or when a session ends with unfinished work.

---

## 1. Project Status

- **Current status:** Deep Audit & Production Hardening Pass Complete (Concurrency Safety, High-Water Mastery, SSRF Guards & Query Cache Invalidation)
- **Current milestone:** Deep Audit & Production Hardening Pass
- **Last updated:** 2026-11-14
- **Current branch:** main

## 2. Project Snapshot

**Product:** Kvasa (`kvasa`) — Open-Source Learn-by-Teaching AI Platform.

**Current objective:** Deep audit and production hardening across concurrency safety, transaction boundaries, mastery score retention, SSRF defenses, and cache invalidation.

**Overall implementation state:** All 4 slices plus deep audit hardening pass are 100% complete and verified. Preserved high-water `mastery_score = max(existing.mastery_score, mastery_score)` and prevented status regression from `"mastered"` to `"partial"`/`"misconception"` in `KnowledgeGraphRepository.upsert_node`. Closed SQLAlchemy `autobegin` read transactions (`await self.session.commit()`) before external Groq HTTP calls in `submit_turn`, `submit_voice_turn`, `evaluate_session`, and `record_session_evaluation`. Handled race-condition `IntegrityError`s in `ensure_curated_sources_seeded` and `get_user_profile` with rollback and retry. Fixed multi-hop subgraph edge query in `KnowledgeGraphRepository.get_edges_for_node` to return all induced edges when `max_depth > 1`. Hardened `JinaReaderClient.fetch` against SSRF targeting private, link-local, and loopback IP literals and hostnames. Fixed historical scorecard `Level 1` display bug by passing live `userProfile` to `TeachingStudio`, and invalidated query keys `["user_profile"]`, `["knowledge_graph"]`, and `["teaching_sessions"]` upon session creation and evaluation. Synchronized `docs/PRD.md` (§1, §13) with `ADR-014`. All backend and frontend test suites pass with 0 skipped tests.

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
| Slice 4: Personal Knowledge Graph, Semantic Edge Synthesis & Interactive Graph Canvas | Completed | `python scripts/check.py` passed (114 backend tests, 25 frontend tests, 0 skipped, 92% coverage) |
| Production Hardening, Transaction Safety & Session History UI Pass | Completed | `python scripts/check.py` passed (118 backend tests, 29 frontend tests, 0 skipped, 92% coverage) |
| Deep Audit & Production Hardening Pass (Concurrency, High-Water Mastery, SSRF, Cache) | Completed | `python scripts/check.py` passed |
| Deployment validation | Pending | Scheduled next |

## 4. Current Work

- **Active task:** Completed Production Hardening & Deep Audit Pass.
- **Objective:** Resolved 8 concrete production defects: preserved high-water mastery scores and prevented status regression on lower-scoring retries in `KnowledgeGraphRepository.upsert_node`; closed SQLAlchemy autobegin read transactions before external Groq calls in `submit_turn`, `submit_voice_turn`, `evaluate_session`, and `record_session_evaluation`; hardened `UserProfile` initialization and curated source seeding against race-condition `IntegrityError`s; fixed multi-hop subgraph edge retrieval in `get_edges_for_node`; added SSRF loopback, link-local, and private IP validation to `JinaReaderClient.fetch`; eliminated the historical scorecard `Level 1` bug by passing live `userProfile` into `TeachingStudio`; ensured TanStack Query cache invalidation across `["user_profile"]`, `["knowledge_graph"]`, and `["teaching_sessions"]`; and synchronized `PRD.md` with `ADR-014`.
- **Relevant files:**
  - `backend/app/infrastructure/integrations/jina_reader.py`
  - `backend/app/modules/sources/service.py`
  - `backend/app/modules/sessions/service.py`
  - `backend/app/modules/knowledge_graph/repository.py`
  - `backend/app/modules/knowledge_graph/service.py`
  - `frontend/src/features/sessions/pages/teaching-studio.tsx`
  - `frontend/src/features/sources/pages/sources-page.tsx`
  - `docs/PRD.md`
  - `docs/PROGRESS.md`
  - `backend/app/modules/knowledge_graph/domain.py`
  - `backend/migrations/versions/0006_knowledge_graph.py`
  - `backend/app/infrastructure/database/model_registry.py`
  - `backend/app/infrastructure/integrations/ai/prompts.py`
  - `backend/app/infrastructure/integrations/ai/rubric_fallback.py`
  - `backend/app/infrastructure/integrations/ai/groq_client.py`
  - `backend/app/modules/sessions/service.py`
  - `backend/app/modules/sessions/public.py`
  - `backend/app/api/v1/router.py`
  - `backend/tests/conftest.py`
  - `backend/tests/integration/conftest.py`
  - `backend/tests/unit/test_knowledge_graph.py`
  - `backend/tests/integration/test_knowledge_graph_api.py`
  - `frontend/src/features/knowledge-graph/types/graph-types.ts`
  - `frontend/src/features/knowledge-graph/api/graph-api.ts`
  - `frontend/src/features/knowledge-graph/components/knowledge-graph-canvas.tsx`
  - `frontend/src/features/knowledge-graph/components/knowledge-graph.test.tsx`
  - `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
  - `frontend/src/features/sessions/pages/teaching-studio.tsx`
  - `frontend/src/features/sources/pages/sources-page.tsx`
  - `docs/PROGRESS.md`
- **Current branch:** main

## 5. Immediate Next Actions

1. Perform end-to-end user acceptance testing across the full product journey.
2. Prepare deployment configurations and production validation.

## 6. Known Issues and Blockers

| Issue | Impact | Status | Next action |
|---|---|---|---|
| None recorded | — | Active | All slices verified |

## 7. Outstanding Decisions

| Decision | Context | Required action |
|---|---|---|
| None recorded | All architecture decisions ADR-011 through ADR-014 accepted in `docs/DECISIONS.md` | Confirmed |

## 8. Verification Snapshot

| Verification | Last result | Notes |
|---|---|---|
| Frontend tests | Passed | 29/29 tests passed (`vitest run`) |
| Backend tests | Passed | 118/118 passed (`pytest` with 92% coverage) |
| Type checks | Passed | Backend Pyright (0 errors), Frontend `tsc -b` (0 errors) |
| Lint checks | Passed | Backend Ruff check & format (clean), Frontend Prettier (clean) |
| Database migrations | Passed | `0006_knowledge_graph` applied to dev & test DBs with zero drift |
| Production build | Passed | Vite build completed cleanly |
