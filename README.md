# Project Starter

A reusable full-stack starter for applications built with **FastAPI, PostgreSQL, React, Vite and TypeScript**. It starts as a feature-first modular monolith and adds optional infrastructure only when a real product requirement justifies it.

The repository includes a small authenticated Projects reference feature. Treat it as an executable example of the intended boundaries, not a product requirement every project must keep.

## Current state

Included:
- Python 3.13 / Node.js 22 runtime pins and committed dependency lockfiles.
- FastAPI application factory, async SQLAlchemy sessions and Alembic migrations.
- Supabase Auth in the browser with independent asymmetric JWT verification in FastAPI.
- Projects create, list, read, update and delete endpoints with owner scoping.
- A React Projects screen with sign-in/sign-up, loading/error states and CRUD interactions.
- PostgreSQL-backed integration tests and deterministic JWKS/JWT verifier tests.
- GitHub Actions for backend, frontend, migration and security checks.

Still intentionally out of scope:
- Organization/team tenancy, invitations, project sharing and roles beyond account ownership.
- Legacy HS256 Supabase JWT-secret verification. Configure asymmetric ES256 or RS256 signing keys.
- Production deployment, Docker images, background workers and optional infrastructure.
- Full browser E2E and automated accessibility scanning.

## Runtime baseline

| Tool | Baseline |
|---|---|
| Python | 3.13 |
| uv | 0.13.x |
| Node.js | 22 (>=22.12.0) |
| pnpm | 10.6.5 |
| PostgreSQL | 17.4 |

Runtime lines are pinned in `.python-version`, `.nvmrc` and `frontend/package.json`.

### Prerequisites

Install Docker Engine/Desktop, Python 3.13, uv 0.13.x, Node.js 22 and pnpm 10.6.5.

Check versions:

**Bash:**
```bash
python --version
uv --version
node --version
pnpm --version
docker --version
```

**PowerShell:**
```powershell
python --version
uv --version
node --version
pnpm --version
docker --version
```

## Configure the application

Copy the root environment template:

**Bash:**
```bash
cp .env.example .env
```

**PowerShell:**
```powershell
Copy-Item .env.example .env
```

Configure these values in the root `.env`:

- `DB_PORT`: Docker Compose database host port (defaults to `5432`). Change this if port 5432 is already bound on your host.
- `APP_DATABASE_URL`: local application database.
- `APP_TEST_DATABASE_URL`: a dedicated test database (pre-configured in `.env.example` as `postgresql+asyncpg://starter:starter@localhost:5432/starter_test`); never point it at production.
- `APP_SUPABASE_URL`: Supabase project URL, used by the backend JWKS verifier.
- `APP_SUPABASE_JWT_AUDIENCE`: normally `authenticated`.
- `APP_GROQ_API_KEY`: Groq API key for Student AI dialogues, Judge Agent rubric evaluation, and Whisper STT (required for AI features).
- `APP_GROQ_LLM_MODEL`: Groq LLM model name (defaults to `llama-3.3-70b-versatile`).
- `APP_GROQ_STT_MODEL`: Groq Whisper speech-to-text model name (defaults to `whisper-large-v3-turbo`).
- `VITE_SUPABASE_URL`: same Supabase project URL for the browser client.
- `VITE_SUPABASE_PUBLISHABLE_KEY`: Supabase publishable key. This is designed to be public; never place a secret/service-role key in a `VITE_*` variable.
- `VITE_API_BASE_URL`: defaults to `/api/v1`; Vite proxies `/api` to the local FastAPI server.

Supabase must use an asymmetric JWT signing key (ES256 or RS256). The backend verifies token signature, issuer, audience, expiration and subject using the public JWKS endpoint. It refreshes keys on cache expiry and when an unfamiliar `kid` is encountered. Legacy HS256 signing is deliberately not accepted by default.

The reference feature stores the validated JWT `sub` in `projects.owner_subject`. It does not assume the local application database is the Supabase Auth database or create foreign keys to `auth.users`.

## Start the application

### 1. Start PostgreSQL

From the repository root:

**Bash / PowerShell:**
```bash
docker compose up -d db
docker compose ps
```

### 2. Apply migrations and run the backend

**Bash:**
```bash
cd backend
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload
```

**PowerShell:**
```powershell
Set-Location backend
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload
```

API documentation: http://localhost:8000/docs

Health endpoints:
- http://localhost:8000/api/v1/health/live
- http://localhost:8000/api/v1/health/ready

Export a static OpenAPI snapshot without starting Uvicorn or connecting to PostgreSQL:

**Bash:**
```bash
uv run --locked python scripts/export_openapi.py
```

**PowerShell:**
```powershell
uv run --locked python scripts/export_openapi.py
```

The default output is `frontend/openapi/openapi.json`. The script resolves paths relative to itself, so it can be run from any working directory.

### 3. Run the frontend

From the repository root in another terminal:

**Bash:**
```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

**PowerShell:**
```powershell
Set-Location frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open http://localhost:5173.

## Reference Projects API

All routes are under `/api/v1/projects` and require a valid Supabase bearer token.

| Method | Route | Behavior |
|---|---|---|
| POST | `/projects` | Create a project owned by the authenticated subject |
| GET | `/projects` | List only the caller's projects (offset pagination, max 100) |
| GET | `/projects/{project_id}` | Read one owned project |
| PATCH | `/projects/{project_id}` | Update name and/or description |
| DELETE | `/projects/{project_id}` | Delete an owned project |

A user cannot provide or change `owner_subject`. A project belonging to another subject is returned as 404 to avoid disclosing whether the record exists. Successful delete returns 204.

## Test the application

Run all automated checks (backend and frontend) using the cross-platform check script from the repository root:

**Bash / PowerShell:**
```bash
python scripts/check.py
```

The backend unit and authentication tests do not need live Supabase credentials. JWT verification tests generate a temporary RSA key and serve a deterministic JWKS document through an in-memory HTTP transport.

The PostgreSQL integration tests require a dedicated local database. Create it once in the Docker PostgreSQL instance:

**Bash / PowerShell:**
```bash
docker compose exec db createdb -U starter -O starter starter_test
```

Then, from `backend/`, set the test database URL for the migration/test process:

**Bash:**
```bash
cd backend
export APP_DATABASE_URL="postgresql+asyncpg://starter:starter@localhost:5432/starter_test"
export APP_TEST_DATABASE_URL=$APP_DATABASE_URL
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --cov=app --cov-report=term-missing
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
```

**PowerShell:**
```powershell
Set-Location backend
$env:APP_DATABASE_URL = "postgresql+asyncpg://starter:starter@localhost:5432/starter_test"
$env:APP_TEST_DATABASE_URL = $env:APP_DATABASE_URL
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --cov=app --cov-report=term-missing
uv run --locked ruff check .
uv run --locked ruff format --check .
uv run --locked pyright
```

The integration tests skip with an explicit reason when `APP_TEST_DATABASE_URL` is not set. They must never fall back to the development or production database.

Frontend checks from `frontend/`:

**Bash:**
```bash
cd frontend
pnpm install --frozen-lockfile
pnpm typecheck
pnpm format:check
pnpm test:run
pnpm build
```

**PowerShell:**
```powershell
Set-Location frontend
pnpm install --frozen-lockfile
pnpm typecheck
pnpm format:check
pnpm test:run
pnpm build
```

## CI and security

GitHub Actions runs:
- Backend tests (including PostgreSQL integration tests) against a fresh PostgreSQL 17.4 service.
- Alembic migrations and model/schema drift checking.
- Ruff, strict Pyright and coverage output.
- Frontend TypeScript, Prettier, Vitest and production build.
- Gitleaks, pip-audit and pnpm audit.
- Weekly Dependabot updates for GitHub Actions, Python and frontend packages.

## Repository map

```text
.
├── .agents/                         # Scoped coding-agent rules
├── .github/                         # CI and dependency updates
├── backend/
│   ├── app/
│   │   ├── api/                     # Versioned API and response contracts
│   │   ├── core/                    # Configuration, middleware, and exception handling
│   │   ├── infrastructure/
│   │   │   ├── auth/                # Supabase JWT/JWKS adapter
│   │   │   └── database/             # SQLAlchemy and session lifecycle
│   │   └── modules/projects/         # Projects feature boundary
│   ├── migrations/
│   ├── scripts/                     # Local developer scripts
│   └── tests/                       # Unit, API and PostgreSQL integration tests
├── docs/                            # Product and engineering standards
├── frontend/src/
│   ├── app/
│   ├── features/auth/
│   ├── features/projects/
│   └── lib/
├── scripts/                         # Repository automation scripts (check.py)
└── compose.yaml
```

## Start a new product from this repository

1. Clone the repository.
2. Replace `docs/PRD.md` with the new product's requirements; keep the filename.
3. Decide whether to retain, adapt or remove the Projects reference feature based on that PRD.
4. Review `docs/DECISIONS.md` and record significant architectural deviations.
5. Implement product-specific vertical slices with corresponding tests.
6. Update `docs/PROGRESS.md` to reflect the actual state.

The Projects feature is an example and should not become a mandatory domain dependency in unrelated applications.
