# Kvasa: Learn-by-Teaching Cognitive Studio

Kvasa is an AI-native cognitive studio implementing the Feynman Technique. Users learn complex technical, scientific, and philosophical topics by explaining them in plain language to an inquisitive, epistemically isolated Student AI. Sessions are evaluated by a Principal Epistemic Judge against ground-truth causal rubrics, minting mastered concepts and synthesizing semantic edges into a personal Knowledge Graph.

Built with **FastAPI, PostgreSQL, React, Vite, and TypeScript** as a feature-first modular monolith.

## Current state

Included:
- Python 3.13 / Node.js 22 runtime pins and committed dependency lockfiles.
- FastAPI application factory, async SQLAlchemy sessions and Alembic migrations.
- Supabase Auth in the browser with independent asymmetric JWT verification in FastAPI.
- Sources ingestion module (`/api/v1/sources`): Curated feed (8 interrelated articles across 5 domains) with hidden ground-truth rubrics and neutral `topic_hooks`, URL extraction via Jina Reader, and raw markdown paste.
- Socratic Teaching Sessions (`/api/v1/sessions`): Sequential Silent Director (`llama-3.1-8b-instant`) + epistemically isolated Student AI (`llama-3.3-70b-versatile`) dialogue loops, zero-spoiler Pre-Flight Checkpoint & `/nudge`, voice recording support (Whisper STT), and zero-percentage Evidence-Based Epistemic Judge verification.
- Personal Knowledge Graph (`/api/v1/graph`): 4-tier epistemic node lifecycle (`misaligned`, `forming`, `grounded`, `synthesized`), recursive CTE (`WITH RECURSIVE`) traversal, LLM catalog selection (`select_relevant_prior_nodes`) + semantic edge synthesis, real-time SQL `VaultTelemetry`, and segmented-ring SVG canvas.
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
- `APP_GROQ_API_KEY`: Groq API key for Student AI dialogues, Judge Agent verification, and Whisper STT (required for AI features).
- `APP_GROQ_LLM_MODEL`: Groq LLM model name (defaults to `llama-3.3-70b-versatile`).
- `APP_GROQ_DIRECTOR_MODEL`: Groq fast model for Silent Director & Catalog Selector (defaults to `llama-3.1-8b-instant`).
- `APP_GROQ_STT_MODEL`: Groq Whisper speech-to-text model name (defaults to `whisper-large-v3-turbo`).
- `VITE_SUPABASE_URL`: same Supabase project URL for the browser client.
- `VITE_SUPABASE_PUBLISHABLE_KEY`: Supabase publishable key. This is designed to be public; never place a secret/service-role key in a `VITE_*` variable.
- `VITE_API_BASE_URL`: defaults to `/api/v1`; Vite proxies `/api` to the local FastAPI server.

Supabase must use an asymmetric JWT signing key (ES256 or RS256). The backend verifies token signature, issuer, audience, expiration and subject using the public JWKS endpoint. It refreshes keys on cache expiry and when an unfamiliar `kid` is encountered. Legacy HS256 signing is deliberately not accepted by default.

The application stores the validated JWT `sub` in `owner_subject` fields across sources, teaching sessions, and knowledge graph tables. It does not assume the local application database is the Supabase Auth database or create foreign keys to `auth.users`.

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

## Kvasa Core API

All routes are under `/api/v1` and require a valid Supabase bearer token (except health checks).

### Sources API (`/api/v1/sources`)
| Method | Route | Description |
|---|---|---|
| GET | `/sources/curated` | List curated articles by domain |
| GET | `/sources` | List user-ingested sources (paginated) |
| POST | `/sources` | Ingest new source via URL extraction or markdown paste |
| GET | `/sources/{source_id}` | Retrieve source detail and content |
| DELETE | `/sources/{source_id}` | Delete an owned user source |

### Teaching Sessions API (`/api/v1/sessions`)
| Method | Route | Description |
|---|---|---|
| POST | `/sessions` | Create a new teaching session for a source |
| GET | `/sessions` | List user's teaching sessions (paginated) |
| GET | `/sessions/{session_id}` | Retrieve session details, dialogue turns, and epistemic debrief |
| POST | `/sessions/{session_id}/turns` | Submit teacher explanation text |
| POST | `/sessions/{session_id}/voice-turns` | Submit teacher explanation audio (Whisper STT) |
| POST | `/sessions/{session_id}/nudge` | Prompt Student AI on a missing `topic_hook` without spoilers |
| POST | `/sessions/{session_id}/evaluate` | Verify session against ground-truth rubric and reveal debrief |
| GET | `/sessions/profile` | Retrieve real-time SQL-computed Vault Telemetry |

### Knowledge Graph API (`/api/v1/graph`)
| Method | Route | Description |
|---|---|---|
| GET | `/graph` | Retrieve user's personal concept graph, edges, and telemetry |
| GET | `/graph/nodes/{node_id}` | Retrieve node detail and connected subgraph edges |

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
├── .github/                         # CI and quality workflows
├── backend/
│   ├── app/
│   │   ├── api/                     # Versioned API routes and schemas
│   │   ├── core/                    # Settings, middleware, exceptions
│   │   ├── infrastructure/
│   │   │   ├── auth/                # Supabase JWT/JWKS verification
│   │   │   ├── database/            # SQLAlchemy async sessions
│   │   │   └── integrations/        # Groq LLM/STT, Jina Reader
│   │   └── modules/
│   │       ├── sources/             # Source ingestion & rubrics
│   │       ├── sessions/            # Socratic dialogue & evaluation
│   │       └── knowledge_graph/     # Personal concept graph & CTEs
│   ├── migrations/                  # Alembic database migrations
│   └── tests/                       # Unit and PostgreSQL integration tests
├── docs/                            # PRD, Architecture, and Engineering standards
├── frontend/src/
│   ├── app/                         # App providers and routing
│   ├── features/
│   │   ├── auth/                    # Supabase authentication panel
│   │   ├── sources/                 # Curated feed & ingestion UI
│   │   ├── sessions/                # Teaching studio & session history
│   │   └── knowledge_graph/         # Interactive graph visualization
│   └── lib/                         # Supabase browser client
├── scripts/                         # Verification scripts (check.py)
└── compose.yaml                     # PostgreSQL Docker service
```
