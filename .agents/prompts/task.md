# Task Contract: Phase 5B — Frontend Pillar Progress Bar, Per-Pillar Scorecard & Graph Integration

## Goal
Connect the frontend Teaching Studio, Evaluation Scorecard, Session History, and Knowledge Graph Inspector to Phase 5A's Path B backend contracts (`covered_pillars_count`, `total_pillars`, `newly_mastered_pillars_count`, `pillar_verdicts`, `mastered_pillar_indices`) using the zinc-obsidian design system.

## Acceptance checks
1. Frontend TypeScript interfaces in `sessions-api.ts` and `graph-types.ts` match `frontend/openapi/openapi.json` accurately for all Path B fields.
2. `StudentBrainMeter` renders a clean segmented `X / N Mechanisms Covered` progress bar (with `font-mono` strictly on numeric counts) and never displays uncovered pillar names; falls back cleanly when `total_pillars === 0`.
3. `EvaluationScorecard` renders per-pillar verdicts (`Mastered`, `Partial`, `Missed`) with Judge reasons, shows `X / N Pillars Mastered`, and labels the retry CTA `"Continue & Master Remaining"` when partial mastery is achieved.
4. `KnowledgeGraphCanvas` Node Inspector and `SessionHistory` surface `X / N Pillars` progress cleanly when `total_pillars > 0`, without box-inside-box clutter or color drift.
5. `python scripts/check.py` passes with 0 errors, 0 skipped tests, and new Vitest component tests covering the segmented pillar bar, per-pillar scorecard verdicts, and partial-retry CTA.

## Files allowed to change
- `frontend/src/features/sessions/api/sessions-api.ts`
- `frontend/src/features/sessions/components/student-brain-meter.tsx`
- `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
- `frontend/src/features/sessions/components/session-history.tsx`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/sessions.test.tsx`
- `frontend/src/features/knowledge-graph/types/graph-types.ts`
- `frontend/src/features/knowledge-graph/components/knowledge-graph-canvas.tsx`
- `frontend/src/features/knowledge-graph/components/knowledge-graph.test.tsx`
- `docs/PROGRESS.md`

## Files forbidden
- `backend/**`
- `frontend/openapi/openapi.json`
- `frontend/package.json`
- `docs/PRD.md`
- `docs/DECISIONS.md`

## Out of scope
- Installing `openapi-typescript` or changing `vite.config.ts` / `router.tsx`.
- Modifying `EditorialReader`, `CuratedFeed`, `SourceIngestForm`, or `AuthPanel`.

## Verify with
- `python scripts/check.py`