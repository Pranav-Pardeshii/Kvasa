# Task Contract: Phase 4 — Impeccable Distill & Duolingo-Grade Focused UI Overhaul

## Goal
Transform Kvasa's frontend from a boxy developer dashboard into a clean, zero-clutter consumer learning app (inspired by Duolingo Web, Brilliant.org, and Impeccable's `distill` and `craft-floor` standards):
1. **Replace Double Headers with a Clean Left Sidebar App Shell (`sources-page.tsx`):** Move the 5 workspace tabs and user XP/Level/Streak telemetry into a fixed left navigation rail on desktop (and clean top/bottom bar on mobile), eliminating the double-header clutter.
2. **Distill `TeachingStudio` into a Distraction-Free Lesson Mode (`teaching-studio.tsx`, `student-brain-meter.tsx`, `studio-input.tsx`, `chat-dialogue.tsx`):**
   - Hide the workspace sidebar during active teaching sessions so the lesson owns the full viewport.
   - Delete the cluttered left telemetry sidebar (`Text Turns`, `Voice Turns`, `Feynman Principle` nested boxes).
   - Flatten the 8 nested bordered boxes into a single centered lesson column (`max-w-3xl mx-auto`) with:
     1. A clean **Top Lesson Bar** (Exit button, compact `StudentBrainMeter` progress bar, and Evaluate CTA).
     2. An **unboxed** central conversation stream directly on the canvas.
     3. A **single-border** floating composer dock at the bottom (`studio-input.tsx` without a `textarea` box nested inside another bordered card).
3. **Purge Developer Slop & Muddy Colors (`styles.css`, `curated-feed.tsx`, `my-sources.tsx`, `source-ingest-form.tsx`, `evaluation-scorecard.tsx`, `session-history.tsx`, `auth-panel.tsx`):**
   - Switch from muddy blue-gray (`#0B0F17` / `#111827` / `#374151`) to crisp neutral zinc-obsidian (`#09090B` canvas, `#121215` elevated surface, `#18181B` interactive surface, `#27272A` 1px borders) with tactile **Emerald (`#10B981`)** primary actions, **Amber (`#F59E0B`)** XP/Streak badges, and **Coral (`#F43F5E`)** jargon callouts.
   - Remove fake `01 //` numbering and `"Hidden Rubric Ready"` developer jargon from `curated-feed.tsx`.
   - Use `Plus Jakarta Sans` (loaded in `index.html`) as the primary UI & heading font across the app, reserving `Newsreader` strictly for the `EditorialReader` article body and `JetBrains Mono` strictly for numbers, scores, and timers.

## Acceptance Checks
- **Zero Nested-Box Clutter in `TeachingStudio`:**
  - `TeachingStudio` renders as a focused, single-column lesson layout (`max-w-3xl mx-auto`) with no left sidebar of `Text Turns` / `Voice Turns` boxes, no outer bordered box wrapping `ChatDialogue`, and a single-border composer dock in `StudioInput`.
- **Clean Left-Rail Workspace Shell (`sources-page.tsx`):**
  - When browsing (`Curated Feed`, `My Sources`, `Ingest Source`, `Knowledge Graph`, `Session History`), navigation and XP/Level telemetry live in a clean left sidebar rail on desktop, leaving the main content area uncluttered.
- **Impeccable `craft-floor` Compliance:**
  - No `01 //` fake card numbering or `"Hidden Rubric Ready"` text on feed cards.
  - Primary typography uses `Plus Jakarta Sans` for UI/headings, `Newsreader` only inside `EditorialReader`, and `JetBrains Mono` only on numeric scores/timers/XP.
- **100% Test Suite Compatibility:**
  - All 38 frontend Vitest tests and all 132 backend pytest tests pass (`python scripts/check.py` with 0 errors and 0 skipped tests).

## Files Allowed to Change
- `.agents/prompts/task.md`
- `.agents/context/DESIGN.md`
- `frontend/index.html`
- `frontend/src/styles.css`
- `frontend/src/features/auth/auth-panel.tsx`
- `frontend/src/features/sources/pages/sources-page.tsx`
- `frontend/src/features/sources/components/curated-feed.tsx`
- `frontend/src/features/sources/components/editorial-reader.tsx`
- `frontend/src/features/sources/components/my-sources.tsx`
- `frontend/src/features/sources/components/source-ingest-form.tsx`
- `frontend/src/features/sessions/pages/teaching-studio.tsx`
- `frontend/src/features/sessions/components/student-brain-meter.tsx`
- `frontend/src/features/sessions/components/chat-dialogue.tsx`
- `frontend/src/features/sessions/components/studio-input.tsx`
- `frontend/src/features/sessions/components/evaluation-scorecard.tsx`
- `frontend/src/features/sessions/components/session-history.tsx`
- `frontend/src/features/knowledge-graph/components/knowledge-graph-canvas.tsx`
- `docs/PROGRESS.md`

## Files Forbidden to Change
- `backend/**`
- `scripts/check.py`

## Out of Scope
- Backend changes or new npm dependencies.

## Verify With
- `python scripts/check.py` (all 8 steps passing with 0 skipped tests)