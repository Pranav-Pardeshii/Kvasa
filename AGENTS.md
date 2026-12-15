# AGENTS.md

## Verification Commands
- Full check (run before finishing): `python scripts/check.py`
- Backend tests: `cd backend && uv run --locked pytest`
- Backend lint & types: `cd backend && uv run --locked ruff check . && uv run --locked pyright`
- Migrations check: `cd backend && uv run --locked alembic upgrade head && uv run --locked alembic check`
- Export OpenAPI (after any API schema change): `cd backend && uv run --locked python scripts/export_openapi.py`
- Frontend checks: `cd frontend && pnpm typecheck && pnpm format:check && pnpm test:run && pnpm build`

## Workflow Preferences
- Inspect existing code before editing; keep changes focused and minimal.
- For nontrivial or ambiguous changes, outline a short plan in chat before editing.
- Never claim a command, test, or check passed unless you actually ran it.
- Prefer already-installed packages (`pyproject.toml`, `package.json`) when a small native solution works. Install new libraries with `uv add` / `pnpm add` when genuinely justified; ask first before adding heavy frameworks or new infrastructure (e.g., Redis, queues, new DB extensions).
- Ask before deleting/weakening tests, breaking public `/api/v1` contracts, or creating a database migration.

## Backend & Database Preferences
- Feature-first modular monolith: `router` (HTTP only) → `service` (business logic + transactions) → `repository` (queries only, never commits). Pure logic in `domain.py` with no FastAPI/SQLAlchemy/I/O.
- Cross-module backend calls go through `<module>/public.py` only.
- Async SQLAlchemy 2.x with `lazy="raise"` on relationships; never share one `AsyncSession` across concurrent tasks.
- Always close/commit open DB read transactions before calling external HTTP/AI APIs.
- Never edit already-applied Alembic migrations; always create a forward migration with a working `downgrade()`.
- Return RFC 9457 `application/problem+json` errors via centralized handlers (malformed JSON = 400, schema validation = 422); never return ORM models or leak secrets/stack traces.
- Test auth boundaries, failure paths, and PostgreSQL persistence (not mocks for DB behavior).

## Security & Domain Invariants
- Backend enforces all authorization using verified Supabase JWT `sub` (`owner_subject`); never trust client-supplied user IDs. Return **HTTP 404** (concealment) on cross-user access.
- Keep Student AI epistemically isolated: never expose source markdown or hidden rubric answers to Student AI or active-session client responses.
- Never introduce hardcoded fake AI fallbacks in production code (mock external HTTP only in tests).

## Frontend & Design Preferences
- Use the Option B Oil-Sketchbook semantic tokens (`[data-theme="linen"]` / `[data-theme="nocturne"]`) and utility classes (`.sketch-box`, `.btn-brush`, `.btn-ink`, `.pigment-tag`) in `frontend/src/styles.css` instead of scattering raw hex values.
- Font roles: `Lora` (`font-display`/`font-serif`/`font-sans`) for unified titles, prose, dialogue, and controls; `Caveat` (`font-hand`) strictly for hand-inked signature accents (wordmark, journal page headings, Reader margin notes, Atlas SVG labels); and `JetBrains Mono` (`font-mono`) strictly for numeric telemetry, timers, and code.
- Use Lucide React for UI icons (never emojis), Radix primitives (`@radix-ui/react-dialog`, `@radix-ui/react-popover`) for overlays, and restrained ink/paper `motion` transitions (no harsh neon glows or 3D tilt gimmicks).
- Keep UI crisp and intentional: avoid generic AI-slop, nested card-in-card clutter, decorative eyebrow tags, or fabricated gamification metrics (XP/percentages).
- Handle loading, empty, error, and disabled states explicitly; maintain WCAG AA contrast, semantic HTML, and desktop + mobile responsiveness.