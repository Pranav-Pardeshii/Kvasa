# Task Contract

## Goal

Execute Slice 1 for Kvasa: decommission the reference `projects` module across backend and frontend (`ADR-011`), implement the `sources` module (`FR-001`, `FR-002`, `FR-003`, `FR-010`) with Curated Reader Feed, Jina Reader URL ingestion + raw Markdown fallback (`ADR-013`), and hidden Ground-Truth Rubric extraction via Groq HTTPX (`ADR-012`), and deliver the Cognitive Studio Reader & Source Ingestion UI.

## Acceptance checks

1. The `projects` module is removed (`backend/app/modules/projects/` and `frontend/src/features/projects/` deleted), and migration `0003_sources_and_rubrics.py` cleanly drops `projects` and creates `sources` and `rubrics`.
2. `Settings` in `backend/app/core/config.py` and `.env.example` stay 100% synchronized (`APP_GROQ_API_KEY`, `APP_GROQ_LLM_MODEL`, `APP_GROQ_STT_MODEL`, `APP_JINA_READER_BASE_URL`) and `test_env_example.py` passes.
3. `GET /api/v1/sources/curated` returns pre-seeded curated articles across all 5 domains (`tech`, `science`, `psychology`, `economics`, `philosophy`) with optional `domain` filtering (`AC-001`).
4. `POST /api/v1/sources` supports both public `url` ingestion (via Jina Reader HTTPX adapter with content validation) and raw `title` + `content_markdown` submission (`AC-002`), extracts and persists a hidden `Rubric` (`core_concepts`, `causal_claims`, `target_jargon`, `common_misconceptions`) without holding a DB transaction open during external HTTP calls (`AC-003`), and never exposes the rubric in API responses.
5. `GET /api/v1/sources`, `GET /api/v1/sources/{source_id}`, and `DELETE /api/v1/sources/{source_id}` enforce strict `owner_subject` isolation, returning HTTP 404 for cross-user access or deleting curated sources (`AC-010`).
6. The React frontend implements the Cognitive Studio `SourcesPage` (Curated Feed domain filter, Editorial Reader view with dark/light surface toggle, and Source Ingestion form with URL + raw Markdown fallback) using Lucide icons and zero emojis.
7. All unit, PostgreSQL integration, and frontend Vitest tests pass via `python scripts/check.py` with 0 skipped tests when `APP_TEST_DATABASE_URL` is configured.

## Files allowed to change

- `.agents/prompts/task.md`
- `.env.example`
- `backend/app/core/config.py`
- `backend/app/main.py`
- `backend/app/api/v1/router.py`
- `backend/app/infrastructure/database/model_registry.py`
- `backend/app/infrastructure/integrations/**`
- `backend/app/modules/projects/**`
- `backend/app/modules/sources/**`
- `backend/migrations/versions/0003_sources_and_rubrics.py`
- `backend/tests/**`
- `frontend/index.html`
- `frontend/src/styles.css`
- `frontend/src/app/router.tsx`
- `frontend/src/features/projects/**`
- `frontend/src/features/sources/**`
- `docs/PROGRESS.md`

## Files forbidden

- `backend/migrations/versions/0001_initial.py`
- `backend/migrations/versions/0002_projects.py`
- `docs/DESIGN.md`
- `docs/ARCHITECTURE.md`
- `docs/API.md`
- `docs/DATABASE.md`
- `docs/TESTING.md`

## Out of scope

- Interactive Student AI chat turns, voice audio transcription endpoints, Judge scoring, and Knowledge Graph visualization (scheduled for Slices 2–4).
- Adding any new Python or npm dependencies (use existing `httpx`, `lucide-react`, `tailwindcss`).

## Verify with

- `python scripts/check.py`