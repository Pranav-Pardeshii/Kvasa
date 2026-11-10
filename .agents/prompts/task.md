# Task Contract

## Goal

Replace the blank starter `docs/PRD.md` template with the authoritative PRD for **Kvasa (Learn-by-Teaching AI Platform)**, record project-specific architectural decisions (`ADR-011` to `ADR-014`) in `docs/DECISIONS.md`, create `.agents/context/PRODUCT.md` and `.agents/context/DESIGN.md`, and update `docs/PROGRESS.md`.

## Acceptance checks

1. `docs/PRD.md` defines all functional requirements (`FR-001` to `FR-010`), testable acceptance criteria (`AC-001` to `AC-010`), data ownership, permission matrix, and state transitions for **Kvasa** with no placeholder template text remaining.
2. `docs/DECISIONS.md` preserves `ADR-001` through `ADR-010` intact and appends `ADR-011` (Removal of Reference Projects Module), `ADR-012` (Groq LLM & Whisper STT Integration via HTTPX), `ADR-013` (Jina Reader & Curated Feed Ingestion), and `ADR-014` (PostgreSQL + pgvector Hybrid Knowledge Graph).
3. `.agents/context/PRODUCT.md` and `.agents/context/DESIGN.md` exist and define the "Cognitive Studio" visual system for Kvasa without modifying `docs/DESIGN.md`.
4. `docs/PROGRESS.md` reflects the completed PRD and architectural alignment milestone.
5. `python scripts/check.py` passes with 0 failures.

## Files allowed to change

- `.agents/prompts/task.md`
- `docs/PRD.md`
- `docs/DECISIONS.md`
- `docs/PROGRESS.md`
- `.agents/context/PRODUCT.md`
- `.agents/context/DESIGN.md`

## Files forbidden

- `docs/DESIGN.md`
- `docs/ARCHITECTURE.md`
- `docs/API.md`
- `docs/DATABASE.md`
- `docs/TESTING.md`
- `backend/**`
- `frontend/**`

## Out of scope

- Removing the `projects` module or writing database migrations (scheduled for Slice 1).
- Adding Python or npm dependencies.

## Verify with

- `python scripts/check.py`