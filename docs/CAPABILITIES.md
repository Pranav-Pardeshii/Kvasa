# Capabilities Matrix

This document tracks the current implementation status of tools, libraries, and behaviors referenced across the documentation and agent rules.

> **Rule:** Never import or call anything marked `Planned-NOT installed` or `Not implemented` without first installing or implementing it as part of the task.

| Capability | Status | Evidence Path |
|---|---|---|
| **FastAPI** | Installed | `backend/pyproject.toml:9` |
| **SQLAlchemy (async)** | Installed | `backend/pyproject.toml:13` |
| **asyncpg** | Installed | `backend/pyproject.toml:8` |
| **Alembic** | Installed | `backend/pyproject.toml:7` |
| **PyJWT[crypto]** | Installed | `backend/pyproject.toml:12` |
| **pydantic-settings** (Pydantic v2) | Installed | `backend/pyproject.toml:11` |
| **httpx** | Installed | `backend/pyproject.toml:10` |
| **uvicorn** | Installed | `backend/pyproject.toml:14` |
| **Ruff** | Installed | `backend/pyproject.toml:24` |
| **Pyright** (strict mode) | Installed | `backend/pyproject.toml:20`, `backend/pyproject.toml:48` |
| **pytest / pytest-asyncio / pytest-cov** | Installed | `backend/pyproject.toml:21-23` |
| **cryptography** | Installed | `backend/pyproject.toml:19` |
| **Import Linter** | Planned-NOT installed | `backend/pyproject.toml` (absent), `.agents/rules/backend.md:19`, `docs/ARCHITECTURE.md:204` |
| **React** | Installed | `frontend/package.json:25` |
| **Vite** | Installed | `frontend/package.json:44` |
| **TypeScript** (strict mode) | Installed | `frontend/package.json:43` |
| **Tailwind CSS** | Installed | `frontend/package.json:42` |
| **React Router** | Installed | `frontend/package.json:27` |
| **TanStack Query** | Installed | `frontend/package.json:23` |
| **Lucide React** | Installed | `frontend/package.json:24` |
| **Supabase JS Client** (`@supabase/supabase-js`) | Installed | `frontend/package.json:22` |
| **Prettier** | Installed | `frontend/package.json:41` |
| **Vitest** | Installed | `frontend/package.json:45` |
| **React Testing Library** (`@testing-library/*`) | Installed | `frontend/package.json:31-34` |
| **openapi-typescript** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:18`, `docs/API.md:616` |
| **openapi-fetch** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:18`, `docs/API.md:617` |
| **React Hook Form** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:12`, `docs/DECISIONS.md:209` |
| **Zod** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:12`, `docs/DECISIONS.md:210` |
| **shadcn/ui** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:12`, `docs/DECISIONS.md:211` |
| **ESLint** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/frontend.md:14`, `docs/TESTING.md:434` |
| **Playwright** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/testing.md:16`, `docs/TESTING.md:94` |
| **axe-core** | Planned-NOT installed | `frontend/package.json` (absent), `.agents/rules/testing.md:17`, `docs/TESTING.md:95` |
| **RFC 9457 Problem Details schema** | Installed | `backend/app/api/schemas.py:10-19` |
| **Centralized exception handlers** | Installed | `backend/app/core/exceptions.py:19-76`, `backend/app/main.py:54-57` |
| **JSON malformed 400 vs schema validation 422** | Installed | `backend/app/core/exceptions.py:50-51` |
| **Documented error responses in OpenAPI** (`responses=`) | Installed | `backend/app/modules/projects/router.py:20-26` |
| **Asymmetric Supabase JWT verification** (ES256/RS256) | Installed | `backend/app/infrastructure/auth/supabase.py:13,25-109` |
| **`request_id` in Problem Details body** | Installed | `backend/app/api/schemas.py:19`, `backend/app/core/exceptions.py:38,73,93` |
| **`X-Request-ID` response header generation** | Installed | `backend/app/core/middleware.py:30-34`, `backend/app/core/exceptions.py:41,75,95` |
| **Request tracing middleware** (`core/middleware.py`) | Installed | `backend/app/core/middleware.py:11-36`, `backend/app/main.py:65` |
| **Optional auth dependency** (`get_optional_user`) | Not implemented | `backend/app/api/v1/deps.py` (defines only `get_current_principal`) |
| **Contract generation script** (`pnpm gen:api`) | Not implemented | `frontend/package.json` (script absent) |

