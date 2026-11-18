# Task Contract: Phase 4.1 — UI Surgical Fix, Mobile Responsiveness & Reader Polish

## Goal
Resolve all leftover Phase 4 visual/color drift, nested `<main>` landmarks, `390x844` mobile layout collisions, `StudioInput` data-loss/mic-leak bugs, and raw Markdown rendering defects in `EditorialReader` and `CuratedFeed`, and add missing frontend tests for `SourcesPage`, `AuthPanel`, and `StudioInput`.

## Acceptance checks
1. Zero leftover `#0B0F17`, `#111827`, `#374151`, `#3B82F6`, `#F9FAFB`, `#D1D5DB`, `#9CA3AF`, or `slate-*` classes in `frontend/src/features/**` (outside intentional semantic status tokens).
2. Login view (`SourcesPage` unauthenticated + `AuthPanel`) has strictly one `<h1>` and zero eyebrow labels above headings; form labels and prose section headers use `Plus Jakarta Sans` (`font-sans`), reserving `font-mono` for numeric scores, XP, timers, and code/markdown editors.
3. `TeachingStudio` has zero nested `<main>` landmarks, zero nested boxes inside `StudioInput` during recording, and preserves textarea input if `onSendText` throws while stopping media stream tracks on unmount.
4. `390x844` mobile layouts work without overlap or vertical bloat: collapsible mobile nav drawer/bar in `SourcesPage`, compact non-crushed top bar in `TeachingStudio`, hidden keyboard hint on `< sm` in `StudioInput`, and stacked responsive HUD + viewport-aware centering in `KnowledgeGraphCanvas`.
5. `CuratedFeed` previews strip inline markdown markers (`**`, `*`, `` ` ``) and `EditorialReader` renders inline `**bold**`, `*italic*`, `` `code` ``, and numbered lists cleanly without `dangerouslySetInnerHTML`.
6. `.agents/context/DESIGN.md` matches the Phase 4 zinc-obsidian palette and typography.
7. `python scripts/check.py` passes with 0 errors and 0 skipped tests, with new tests covering `SourcesPage`, `AuthPanel`, and `StudioInput` failure preservation.

## Files allowed to change
- `frontend/src/features/knowledge-graph/components/knowledge-graph-canvas.tsx`
- `frontend/src/features/knowledge-graph/components/knowledge-graph.test.tsx`
- `frontend/src/features/sessions/components/student-brain-meter.tsx`
- `frontend/src/features/sessions/components/chat-dialogue.tsx`
- `frontend/src/features/sessions/components/studio-input.tsx`
- `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
- `frontend/src/features/sessions/components/session-history.tsx`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/sessions.test.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`
- `frontend/src/features/sources/components/curated-feed.tsx`
- `frontend/src/features/sources/components/editorial-reader.tsx`
- `frontend/src/features/sources/components/source-ingest-form.tsx`
- `frontend/src/features/sources/components/sources.test.tsx`
- `frontend/src/features/auth/auth-panel.tsx`
- `.agents/context/DESIGN.md`
- `docs/PROGRESS.md`

## Files forbidden
- `backend/**`
- `frontend/openapi/openapi.json`
- `frontend/package.json`
- `docs/PRD.md`
- `docs/DECISIONS.md`

## Out of scope
- Adding new npm dependencies (no markdown libraries, no Playwright installation in this task).
- Changing backend APIs, schemas, or `SessionService` evaluation logic.
- Refactoring URL routing for reader/studio deep-linking.

## Verify with
- `python scripts/check.py`