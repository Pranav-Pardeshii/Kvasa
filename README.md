# Kvasa

Kvasa is an open-source, learn-by-teaching web application that turns passive reading into verified causal understanding using the Feynman Technique. Instead of lecturing or issuing percentage scores, an epistemically isolated Student AI probes a learner's plain-language explanations under the direction of a hidden pedagogical model, an independent Judge verifies each mechanism against a hidden ground-truth rubric, and verified concepts accumulate in a personal PostgreSQL Knowledge Graph.

Built for self-directed learners, engineers, and researchers—and structured as a reference full-stack application with strict per-user tenant isolation, deterministic AI guardrails, and an automated PostgreSQL-backed verification suite.

## Problem and Approach

Reading articles or asking a conventional LLM tutor to summarize a topic reinforces passive recognition rather than causal recall. Kvasa inverts that loop:

1. **Read or ingest material:** Choose from 8 pre-seeded curated articles across 5 domains (`tech`, `science`, `psychology`, `economics`, `philosophy`), import a public URL via Jina Reader, or paste raw Markdown.
2. **Extract a hidden rubric:** On ingestion, the backend decomposes the source into a ground-truth rubric (`core_concepts`, 1:1 aligned neutral `topic_hooks`, `causal_claims`, `target_jargon`, and `common_misconceptions`). The rubric is never returned to the browser or exposed to the Student AI.
3. **Teach an isolated Student AI:** Through typed explanations or recorded voice turns (transcribed via Groq Whisper), the learner explains the topic in plain language. Behind a one-way mirror, a Silent Director (`APP_GROQ_DIRECTOR_MODEL`, e.g., `openai/gpt-oss-20b` or `openai/gpt-oss-120b` on Groq's free tier; code default `llama-3.1-8b-instant`) evaluates rubric coverage and passes a single pedagogical directive to the Student AI (`APP_GROQ_LLM_MODEL`, e.g., `openai/gpt-oss-120b`; code default `llama-3.3-70b-versatile`), which knows only the topic title, domain, jargon watchlist, and conversation history.
4. **Close gaps before locking:** A zero-spoiler Pre-Flight Check displays `X of N` mechanisms covered and neutral 2–5 word `topic_hooks`, letting the learner ask for a targeted `/nudge` or submit for verification.
5. **Verify and synthesize:** An independent Judge evaluates the transcript against the hidden rubric using per-mechanism verdicts (`solid`, `shaky`, `untouched`, `previously_verified` with verbatim evidence quotes) and three binary epistemic gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`). Grounded concepts are linked into the user's personal Knowledge Graph with typed semantic edges.

## Implemented Capabilities

### Source Ingestion and Ground-Truth Rubrics
- **Curated Reader Feed:** 8 pre-seeded articles spanning distributed consensus (Raft), Write-Ahead Logging, the CAP theorem, CRISPR-Cas9, the Testing Effect, Spaced Repetition, Opportunity Cost, and the Gettier Problem, rendered in a distraction-free reader with dark obsidian and warm parchment themes.
- **URL Extraction with SSRF Guardrails:** Fetches external articles via Jina Reader (`https://r.jina.ai`), rejecting non-HTTP(S) schemes, credentials in URLs, `.local` hostnames, and private, loopback, link-local, reserved, or unspecified IP addresses.
- **Raw Markdown Fallback:** Supports direct title and Markdown submission when target pages block extraction or are behind paywalls.
- **Hidden Rubric Generation:** Extracts structured rubrics via Groq LLM (`APP_GROQ_LLM_MODEL`, e.g., `openai/gpt-oss-120b`) with XML tag sandboxing around untrusted article text (`<article_title>`, `<article_content>`).

### Teaching Studio and Socratic Pipeline
- **Text and Voice Input:** Supports keyboard submission (`POST /api/v1/sessions/{session_id}/turns`) and browser `MediaRecorder` audio capture (`POST /api/v1/sessions/{session_id}/voice-turns`, up to 10 MB) transcribed via Groq Whisper (`whisper-large-v3-turbo`) with phonetic STT tolerance.
- **Sequential Silent Director + Student AI:** Separates hidden rubric grading (`APP_GROQ_DIRECTOR_MODEL`, e.g., `openai/gpt-oss-20b` or `openai/gpt-oss-120b`) from the epistemically isolated Student AI (`APP_GROQ_LLM_MODEL`, e.g., `openai/gpt-oss-120b`) across 7 pedagogical directives (`CALL_OUT_JARGON`, `PROBE_MECHANISM_GAP`, `ASK_COUNTERFACTUAL`, `ASK_CROSS_CONCEPT_ANALOGY`, `NUDGE_MISSING_SCOPE`, `PARK_STALLED_AND_MOVE_ON`, `WRAP_UP_FOR_VERIFICATION`).
- **Deterministic Guardrails:** Enforces monotonic high-water pillar merging within a session, a 2-probe stall escape that pivots to another unaddressed pillar, a dynamic user turn ceiling (`min(8, max(4, 2 * total_pillars))`), mandatory counterfactual or cross-concept analogy defense before readiness, and a short-input clamp (`< 6` words cannot advance comprehension stage).
- **Zero-Spoiler Pre-Flight Checkpoint:** Shows blind pillar counts (`covered_pillars_count / total_pillars`), neutral `missing_topic_hooks`, and any `flagged_tension`, with one-click `POST /api/v1/sessions/{session_id}/nudge` continuation.

### Epistemic Verification and Knowledge Graph
- **Zero-Percentage Epistemic Debrief:** Replaces numeric scores and XP with per-mechanism verdicts (`solid`, `shaky`, `untouched`, `previously_verified`), verbatim `evidence_quote` excerpts, `gap_note` diagnostics, three binary gates, and a mentor `debrief_summary`.
- **Incremental Multi-Session Mastery:** Maintains a 1:1 mapping per user between a source and a `ConceptNode`. Subsequent sessions preserve previously verified pillar indices without re-penalizing skipped foundation pillars.
- **4-Tier Epistemic Lifecycle:** A single pure domain function (`determine_node_status`) governs transitions across `misaligned`, `forming`, `grounded`, and `synthesized`.
- **Catalog Selection and Semantic Edge Synthesis:** Selects up to 2–3 genuinely related prior `grounded`/`synthesized` nodes from a catalog of up to 150 summaries (`APP_GROQ_DIRECTOR_MODEL`), synthesizes typed directed edges (`prerequisite_for`, `causal_mechanism`, `analogous_structure`, `contrasts_with`, `extends`) via `APP_GROQ_LLM_MODEL`, and retroactively promotes coherently bridged `grounded` prior nodes to `synthesized`.
- **Recursive CTE Traversal and Interactive Canvas:** Queries connected node neighborhoods in PostgreSQL using `WITH RECURSIVE` CTEs and renders draggable obsidian SVG nodes with connection-scaled radii, segmented pillar verification rings, domain pips, status/domain filters, and real-time SQL `VaultTelemetry`.

### Security, Isolation, and API Hardening
- **Asymmetric JWT Verification:** Browser authenticates with Supabase Auth; FastAPI verifies `ES256`/`RS256` bearer tokens locally against the project's JWKS endpoint with a bounded 300s key cache and 30s rate-limited unknown-`kid` refresh.
- **Strict Tenant Isolation:** Every user-owned resource (`sources`, `teaching_sessions`, `concept_nodes`, `concept_edges`) is scoped by `owner_subject = jwt.sub`. Cross-user requests return `HTTP 404` to conceal resource existence.
- **Rate Limiting and Structured Errors:** Per-principal in-memory sliding-window rate limiter on AI endpoints (`429 Too Many Requests` with `Retry-After`), RFC 9457 `application/problem+json` error responses, and `X-Request-ID` correlation across middleware and handlers.

## System Architecture

Kvasa is structured as a **feature-first modular monolith** on the backend paired with a feature-sliced React SPA on the frontend. Backend business modules (`sources`, `sessions`, `knowledge_graph`) own their SQLAlchemy models, repositories, services, and routers, and interact with one another exclusively through explicit `public.py` module interfaces.

```mermaid
flowchart LR
    User["Learner Browser"] --> SPA["React 19 + Vite SPA"]
    SPA -->|"Sign-in / Refresh"| SupaAuth["Supabase Auth"]
    SPA -->|"HTTPS + Bearer JWT (/api/v1)"| API["FastAPI App Factory"]

    subgraph Backend["FastAPI Modular Monolith"]
        MW["RequestIdMiddleware + CORS + RFC 9457 Handlers"]
        Deps["Auth & Rate Limit Deps (SupabaseJWTVerifier, SlidingWindowRateLimiter)"]
        SourcesMod["sources module (Feed, Ingestion, Hidden Rubrics)"]
        SessionsMod["sessions module (Studio, Director/Student, Judge, Telemetry)"]
        GraphMod["knowledge_graph module (Lifecycle, Catalog, CTE Queries)"]

        API --> MW --> Deps
        Deps --> SourcesMod
        Deps --> SessionsMod
        Deps --> GraphMod
        SessionsMod -->|"public.py contracts"| SourcesMod
        SessionsMod -->|"public.py contracts"| GraphMod
        GraphMod -->|"public.py contracts"| SessionsMod
    end

    SourcesMod -->|"asyncpg / SQLAlchemy"| PG["PostgreSQL 17.4"]
    SessionsMod -->|"asyncpg / SQLAlchemy"| PG
    GraphMod -->|"WITH RECURSIVE CTE"| PG

    SourcesMod -->|"GET /{url}"| Jina["Jina Reader (r.jina.ai)"]
    SourcesMod -->|"Rubric JSON"| GroqLLM["Groq Chat Completions (LLM / Director)"]
    SessionsMod -->|"Director, Student & Judge"| GroqLLM
    SessionsMod -->|"Audio multipart upload"| GroqSTT["Groq Whisper (whisper-large-v3-turbo)"]
    GraphMod -->|"Catalog & Edge Synthesis"| GroqLLM
```

## Core Workflows

### 1. Sequential Silent Director to Epistemically Isolated Student Turn

To prevent the Student AI from leaking answers while still guiding the learner away from jargon crutches and skipped mechanisms, every teaching turn runs a two-stage pipeline over `httpx.AsyncClient` after closing any active database read transaction:

```mermaid
sequenceDiagram
    actor Learner
    participant API as FastAPI SessionService
    participant DB as PostgreSQL
    participant Director as Silent Director (APP_GROQ_DIRECTOR_MODEL)
    participant Guard as Python Guardrails
    participant Student as Student AI (APP_GROQ_LLM_MODEL)

    Learner->>API: POST /sessions/{id}/turns (or /voice-turns via Whisper)
    API->>DB: Load session, rubric, prior verified indices, turns
    DB-->>API: Session state + hidden rubric
    API->>DB: Commit/close read transaction before external AI calls

    API->>Director: Hidden core_concepts, topic_hooks, jargon, misconceptions, transcript
    Director-->>API: pillar_states, flagged_jargon, suspected_misconception, next_directive

    API->>Guard: Apply monotonic pillar merge, 2-probe stall escape, turn ceiling, stress-test check
    Guard-->>API: Resolved directive + optional target_topic_hook (only on NUDGE_MISSING_SCOPE)

    Note over API,Student: Strict Epistemic Isolation: core_concepts, causal_claims, and misconceptions are NEVER sent
    API->>Student: Topic title, domain, jargon watchlist, history, directive
    Student-->>API: Socratic reply, flagged_jargon, comprehension_stage

    API->>DB: Persist user_turn, student_turn, pillar_states, ready_to_verify
    API-->>Learner: TurnExchangeResponse (counts & neutral missing_topic_hooks only)
```

### 2. Atomic Epistemic Verification and Knowledge Graph Synthesis

When the learner finishes a session (`POST /api/v1/sessions/{session_id}/evaluate`):

1. **Idempotency and Concurrency Lock:** Completed sessions return their persisted debrief immediately. Active sessions execute an atomic conditional update (`UPDATE teaching_sessions SET status = 'evaluating' WHERE status = 'active'`) via `try_begin_evaluation()`. Concurrent evaluation attempts receive `HTTP 409 Conflict`; upstream AI failures roll back and restore `status = 'active'`.
2. **Independent Judge Evaluation:** `GroqClient.evaluate_session()` sends the sandboxed `<teaching_transcript>`, `<ground_truth_rubric>`, `<prior_verified_indices>`, and `<matched_prior_nodes>` to `APP_GROQ_LLM_MODEL` (e.g., `openai/gpt-oss-120b`). Previously verified pillars from earlier sessions default to `previously_verified` without penalty unless explicitly contradicted.
3. **Authoritative Status and Edge Synthesis:** `KnowledgeGraphService.record_session_evaluation()` computes the union of verified pillar indices across sessions and passes all epistemic gates into `determine_node_status()`. If the concept reaches `grounded` or `synthesized`, `select_relevant_prior_nodes()` and `synthesize_graph_connections()` mint semantic edges and promote coherently bridged prior `grounded` nodes to `synthesized`.

## Data Model and Epistemic Lifecycle

Kvasa persists all state in six PostgreSQL tables managed by SQLAlchemy 2.x async models and Alembic migrations (`0001` through `0008`).

```mermaid
erDiagram
    sources ||--o| rubrics : "has hidden rubric"
    sources ||--o{ teaching_sessions : "studied in"
    sources ||--o{ concept_nodes : "1 node per owner+source"
    teaching_sessions ||--o{ session_turns : "contains ordered turns"
    teaching_sessions ||--o{ concept_nodes : "last_session_id"
    concept_nodes ||--o{ concept_edges : "source_node_id"
    concept_nodes ||--o{ concept_edges : "target_node_id"

    sources {
        uuid id PK
        string owner_subject "NULL for curated sources"
        string title
        string url
        string domain
        text content_markdown
        boolean is_curated
    }

    rubrics {
        uuid id PK
        uuid source_id FK
        jsonb core_concepts
        jsonb topic_hooks
        jsonb causal_claims
        jsonb target_jargon
        jsonb common_misconceptions
    }

    teaching_sessions {
        uuid id PK
        string owner_subject
        uuid source_id FK
        string status "active | evaluating | completed"
        string comprehension_stage
        jsonb covered_pillar_indices
        int total_pillars
        jsonb pillar_states
        jsonb pillar_verdicts
        text misconception_caught
        jsonb unresolved_jargon
        boolean stress_test_passed
        boolean ready_to_verify
        jsonb matched_prior_nodes
        jsonb referenced_prior_node_ids
    }

    session_turns {
        uuid id PK
        uuid session_id FK
        string role "user | student"
        text content
        jsonb flagged_jargon
        string input_mode "text | voice"
        int turn_order
    }

    concept_nodes {
        uuid id PK
        string owner_subject
        uuid source_id FK
        uuid last_session_id FK
        string concept_name
        string domain
        string status "misaligned | forming | grounded | synthesized"
        text summary
        jsonb verified_pillar_indices
        int total_pillars
    }

    concept_edges {
        uuid id PK
        string owner_subject
        uuid source_node_id FK
        uuid target_node_id FK
        string relation_type
        text explanation
        float weight
    }
```

### Concept Node Epistemic States

Governed by [`determine_node_status`](backend/app/modules/knowledge_graph/domain.py):

| Status | Condition |
|---|---|
| `misaligned` | Uncorrected `misconception_caught` detected before the node reached `grounded` or `synthesized`. |
| `forming` | Partial pillar coverage, non-empty `unresolved_jargon`, or `stress_test_passed` is `false`. |
| `grounded` | All rubric pillars verified (`solid` or `previously_verified`), no misconception, empty `unresolved_jargon`, and `stress_test_passed = true`. |
| `synthesized` | `grounded` requirements satisfied plus at least one synthesized semantic edge or coherently bridged prior node (including retroactive promotion of bridged `grounded` prior nodes). |

## Engineering Decisions and Trade-offs

Full decision history is documented in [docs/DECISIONS.md](docs/DECISIONS.md). Four core architectural choices shape the implementation:

1. **Sequential Silent Director + Isolated Student vs. Single-Prompt Dialogue:**
   - *Implemented:* Each turn runs `analyze_turn_director` (`APP_GROQ_DIRECTOR_MODEL`, e.g., `openai/gpt-oss-20b` or `openai/gpt-oss-120b`; default `llama-3.1-8b-instant`), deterministic Python guardrails in `SessionService.submit_turn()`, and then `generate_student_turn` (`APP_GROQ_LLM_MODEL`, e.g., `openai/gpt-oss-120b`; default `llama-3.3-70b-versatile`).
   - *Why:* Passing the hidden rubric directly to the Student LLM risks subtle answer leakage, while running pillar checks in parallel creates split-brain state between what the student asks and what the progress bar shows.
   - *Trade-off:* Adds a sequential director inference hop to every turn in exchange for strict epistemic isolation and deterministic loop-breaking.

2. **Native `httpx` AI and Ingestion Clients vs. Orchestration Frameworks:**
   - *Implemented:* `GroqClient` and `JinaReaderClient` sit directly on `httpx.AsyncClient` with typed Pydantic payloads and `GroqServiceError`/`JinaReaderError` domain exceptions.
   - *Why:* Avoids framework abstraction churn and lets unit and integration tests swap in deterministic `httpx.MockTransport` fixtures without network calls.
   - *Trade-off:* Prompt construction, JSON fence stripping, and validation live explicitly in [groq_client.py](backend/app/infrastructure/integrations/ai/groq_client.py) and [prompts.py](backend/app/infrastructure/integrations/ai/prompts.py).

3. **PostgreSQL `JSONB` + LLM Catalog Selection + `WITH RECURSIVE` CTEs vs. `pgvector` or Neo4j:**
   - *Implemented:* Graph nodes and directed edges live in standard PostgreSQL tables; multi-hop neighborhood lookups use SQLAlchemy recursive CTEs (`get_connected_node_ids_cte`), and prior-concept matching uses an LLM catalog selector over up to 150 `grounded`/`synthesized` node summaries.
   - *Why:* Eliminates C-extension installation requirements (`pgvector`) and secondary graph databases while replacing earlier fixed-hash SHA-256 vectors that could not capture conceptual analogies.
   - *Trade-off:* Assumes single-user graph scale where up to 150 concise summaries fit cleanly inside the director model's prompt context window.

4. **Transaction Splitting Around External I/O:**
   - *Implemented:* Services explicitly commit/close open read transactions (`if self.session.in_transaction(): await self.session.commit()`) before calling Jina Reader or Groq, and open short write transactions only when persisting results.
   - *Why:* Prevents holding PostgreSQL connections and row locks during slow external HTTP calls or 30-second LLM timeouts.
   - *Trade-off:* Requires explicit atomic state transitions (`active -> evaluating` with rollback recovery) instead of a single request-spanning transaction.

## Technology Stack

| Layer | Technology | Role in Repository |
|---|---|---|
| Backend API | Python 3.13, FastAPI, Uvicorn | Async REST API (`/api/v1`), lifespan management, OpenAPI generation |
| Persistence | PostgreSQL 17.4, SQLAlchemy 2.x, asyncpg, Alembic | Async ORM, JSONB rubric/verdict state, recursive CTE graph queries, migrations `0001`–`0008` |
| Auth & Config | Supabase Auth, PyJWT (`ES256`/`RS256`), pydantic-settings | Asymmetric JWKS signature/claim verification, typed `APP_*` configuration |
| AI & Ingestion | Groq API (`openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `whisper-large-v3-turbo`; code defaults: `llama-3.3-70b-versatile`, `llama-3.1-8b-instant`), Jina Reader, HTTPX | Rubric extraction, Silent Director, Student AI, Judge, Whisper STT, URL-to-Markdown extraction |
| Frontend | React 19, Vite 6, TypeScript 5.8 (strict), TanStack Query, React Router 7, Tailwind CSS v4, Lucide React | Obsidian studio UI, editorial reader, `MediaRecorder` voice capture, SVG Knowledge Graph |
| Quality & Tooling | uv, pnpm, pytest, pytest-asyncio, pytest-cov, Ruff, Pyright (strict), Vitest, React Testing Library, Prettier | Automated backend/frontend testing, static type checking, formatting, and CI verification |

## Project Structure

```text
.
├── .github/workflows/ci.yml            # CI: backend, frontend, pip-audit, pnpm audit, gitleaks
├── backend/
│   ├── app/
│   │   ├── api/                        # ProblemDetails schema, /api/v1 router, auth & rate-limit deps, health
│   │   ├── core/                       # Settings (APP_*), RFC 9457 exception handlers, RequestIdMiddleware, rate limiter
│   │   ├── infrastructure/
│   │   │   ├── auth/supabase.py        # Asymmetric JWKS/JWT verifier (ES256/RS256)
│   │   │   ├── database/               # Declarative Base, async engine/session factory, Alembic model registry
│   │   │   └── integrations/
│   │   │       ├── ai/                 # GroqClient, prompt templates, structured Pydantic AI payloads
│   │   │       └── jina_reader.py      # Jina Reader HTTP client with SSRF validation
│   │   └── modules/
│   │       ├── sources/                # Curated feed (8 articles), URL/markdown ingestion, hidden rubrics
│   │       ├── sessions/               # Teaching sessions, Director->Student pipeline, nudge, evaluate, telemetry
│   │       └── knowledge_graph/        # Pure node status domain logic, recursive CTE queries, catalog & edge synthesis
│   ├── migrations/versions/            # Alembic revisions 0001 through 0008
│   ├── scripts/export_openapi.py       # Offline deterministic OpenAPI exporter
│   ├── tests/                          # Unit tests and PostgreSQL-backed integration/E2E tests
│   ├── Dockerfile                      # Production Python 3.13 container image
│   └── pyproject.toml                  # uv dependencies, Ruff, Pyright (strict), pytest configuration
├── docs/                               # PRD, Architecture, API, Database, Design, Testing, ADRs, Capabilities, Progress
├── frontend/
│   ├── openapi/openapi.json            # Committed OpenAPI snapshot verified against live FastAPI schema
│   ├── src/
│   │   ├── app/                        # QueryClient + AuthProvider + BrowserRouter
│   │   ├── features/
│   │   │   ├── auth/                   # Supabase sign-in/sign-up panel & session context
│   │   │   ├── sources/                # Curated feed, EditorialReader, SourceIngestForm, MySources
│   │   │   ├── sessions/               # TeachingStudio, StudioInput (text/voice), StudentBrainMeter, EvaluationScorecard
│   │   │   └── knowledge-graph/        # Interactive SVG KnowledgeGraphCanvas, inspectors, Vault Telemetry HUD
│   │   └── lib/                        # Fetch API client & Supabase browser client
│   └── package.json                    # pnpm scripts, Vite/Vitest/Tailwind/TypeScript dependencies
├── scripts/check.py                    # Cross-platform verification runner (8 backend & frontend checks)
├── .env.example                        # Root environment template
└── compose.yaml                        # Local PostgreSQL 17.4 service
```

## Installation and Getting Started

### Prerequisites

Pinned runtime baselines are defined in [.python-version](.python-version), [.nvmrc](.nvmrc), [backend/pyproject.toml](backend/pyproject.toml), and [frontend/package.json](frontend/package.json):

- **Python** `3.13` (`>=3.13,<3.15`) and **uv** `0.13.x` (`>=0.13,<0.14`)
- **Node.js** `22` (`>=22.12.0`) and **pnpm** `10.6.5`
- **Docker** (for local PostgreSQL `17.4`)
- A **Supabase** project configured with asymmetric JWT signing keys (`ES256` or `RS256`) and a **Groq** API key for live AI features

### 1. Clone and Configure Environment

**PowerShell:**
```powershell
git clone <repository-url>
Set-Location Kvasa
Copy-Item .env.example .env
```

**Bash:**
```bash
git clone <repository-url>
cd Kvasa
cp .env.example .env
```

Populate `.env` with your Supabase project values and `APP_GROQ_API_KEY` (see [Configuration](#configuration)). If you change `DB_PORT` from `5432`, update the port in both `APP_DATABASE_URL` and `APP_TEST_DATABASE_URL` to match.

If you are running on **Groq's free tier**, configure the available OpenAI GPT-OSS models in `.env` (overriding the code defaults in `.env.example`):

```env
APP_GROQ_LLM_MODEL=openai/gpt-oss-120b
APP_GROQ_DIRECTOR_MODEL=openai/gpt-oss-20b # or openai/gpt-oss-120b
APP_GROQ_STT_MODEL=whisper-large-v3-turbo
```

### 2. Start PostgreSQL and Create the Test Database

```powershell
docker compose up -d db
docker compose ps
docker compose exec db createdb -U starter -O starter starter_test
```

### 3. Install Backend Dependencies, Migrate, and Run FastAPI

**PowerShell:**
```powershell
Set-Location backend
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload
```

**Bash:**
```bash
cd backend
uv sync --locked
uv run --locked alembic upgrade head
uv run --locked uvicorn app.main:app --reload
```

- Interactive Swagger UI: `http://localhost:8000/docs`
- Liveness / Readiness: `http://localhost:8000/api/v1/health/live` and `http://localhost:8000/api/v1/health/ready`
- Export OpenAPI snapshot offline (without starting Uvicorn or PostgreSQL): `uv run --locked python scripts/export_openapi.py`

### 4. Install Frontend Dependencies and Run Vite

In a second terminal from the repository root:

**PowerShell:**
```powershell
Set-Location frontend
pnpm install --frozen-lockfile
pnpm dev
```

**Bash:**
```bash
cd frontend
pnpm install --frozen-lockfile
pnpm dev
```

Open `http://localhost:5173`. Vite proxies `/api` requests to `http://127.0.0.1:8000` in development (`frontend/vite.config.ts`).

## Production Deployment (Render + Neon/Supabase + Vercel)

Kvasa deploys cleanly as a split architecture: FastAPI (`backend/Dockerfile`) on **Render**, managed PostgreSQL on **Neon** or **Supabase**, and the React 19 Vite SPA (`frontend/`) on **Vercel**.

### 1. Database (Neon or Supabase PostgreSQL)

1. Provision a PostgreSQL 17 database (or Supabase project database).
2. Construct two `postgresql+asyncpg://` URLs:
   - **Direct / Session URL (for Alembic migrations):** e.g., `postgresql+asyncpg://<user>:<password>@<host>:5432/<db>?ssl=require`
   - **Runtime Application URL (`APP_DATABASE_URL`):** May use either the direct URL or a transaction pooler URL (Supabase port `6543` or Neon/PgBouncer `?pgbouncer=true`). [`create_database_engine`](backend/app/infrastructure/database/session.py) configures `pool_size=5`, `max_overflow=10`, `pool_recycle=300`, `pool_pre_ping=True`, automatically sets `statement_cache_size=0` for transaction poolers, and strips `pgbouncer` before passing connection parameters to `asyncpg`.
3. Apply database migrations against the direct/session Postgres URL before booting the application:
   ```bash
   cd backend
   APP_DATABASE_URL="postgresql+asyncpg://<user>:<password>@<host>:5432/<db>?ssl=require" \
     uv run --no-sync alembic upgrade head
   ```

### 2. Backend API (Render Docker Web Service)

1. Create a new **Web Service** on Render using **Docker** runtime with root directory `backend` (pointing to [backend/Dockerfile](backend/Dockerfile)).
   - The container `CMD` runs `sh -c "uv run --no-sync uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"`, automatically binding Render's dynamic `PORT`.
2. Set **Health Check Path** to `/api/v1/health/ready` (verifies PostgreSQL connectivity) or `/api/v1/health/live`.
3. Set **Pre-Deploy Command** to run migrations automatically on every deploy (if using a pooler URL for runtime, either run migrations via a direct URL in your release step or supply a direct `APP_DATABASE_URL`):
   ```bash
   uv run --no-sync alembic upgrade head
   ```
4. Configure required Render environment variables:
   - `APP_ENVIRONMENT=production`
   - `APP_DATABASE_URL=postgresql+asyncpg://...`
   - `APP_CORS_ORIGINS=["https://<your-app>.vercel.app"]` (strict JSON array; `*` is rejected in production)
   - `APP_SUPABASE_URL=https://<project-ref>.supabase.co`
   - `APP_SUPABASE_JWT_AUDIENCE=authenticated`
   - `APP_GROQ_API_KEY=<your-groq-api-key>`
   - `APP_GROQ_LLM_MODEL=openai/gpt-oss-120b` (or `llama-3.3-70b-versatile` on paid tiers)
   - `APP_GROQ_DIRECTOR_MODEL=openai/gpt-oss-20b` (or `llama-3.1-8b-instant`)
   - `APP_GROQ_STT_MODEL=whisper-large-v3-turbo`

### 3. Frontend SPA (Vercel)

1. Import the repository into Vercel and set **Root Directory** to `frontend`.
   - Framework Preset: **Vite** (`pnpm install --frozen-lockfile`, `pnpm build`, output directory `dist`).
   - [frontend/vercel.json](frontend/vercel.json) rewrites `/(.*)` to `/index.html` so direct visits and browser refreshes on `/feed`, `/library`, `/read/:sourceId`, `/studio/:sessionId`, `/graph`, and `/history` never return `404`.
2. Configure required Vercel environment variables:
   - `VITE_SUPABASE_URL=https://<project-ref>.supabase.co` (must match `APP_SUPABASE_URL`)
   - `VITE_SUPABASE_PUBLISHABLE_KEY=<supabase-anon-or-publishable-key>`
   - `VITE_API_BASE_URL=https://<your-render-service>.onrender.com/api/v1`
3. In your **Supabase Dashboard → Authentication → URL Configuration**, add `https://<your-app>.vercel.app` to **Site URL** and **Redirect URLs**.

## Configuration

Settings are loaded from the root `.env` file via `pydantic-settings` (`backend/app/core/config.py`) and Vite (`frontend/vite.config.ts`). See [.env.example](.env.example).

| Variable | Purpose | Required | Code Default / `.env.example` Value |
|---|---|---|---|
| `DB_PORT` | Host port mapped to Compose PostgreSQL `5432` | No | `5432` |
| `APP_PROJECT_NAME` | FastAPI OpenAPI application title | No | `Kvasa` |
| `APP_ENVIRONMENT` | Runtime mode (`development`, `test`, `production`) | No | `development` (`production` requires `APP_DATABASE_URL` and forbids `*` in CORS) |
| `APP_LOG_LEVEL` | Application log level | No | `INFO` |
| `APP_DATABASE_URL` | Primary async PostgreSQL URL (`postgresql+asyncpg://...`) | Yes (Runtime) | `None` in code; `postgresql+asyncpg://starter:starter@localhost:5432/starter` in `.env.example` |
| `APP_TEST_DATABASE_URL` | Isolated PostgreSQL URL for integration tests | Yes (Full tests) | `None` in code; `postgresql+asyncpg://starter:starter@localhost:5432/starter_test` in `.env.example` |
| `APP_CORS_ORIGINS` | JSON array of allowed browser origins | No | `["http://localhost:5173"]` |
| `APP_SUPABASE_URL` | Supabase project HTTPS origin for JWKS verification | Yes (Auth) | `None` (loopback HTTP permitted for local testing) |
| `APP_SUPABASE_JWT_AUDIENCE` | Expected JWT `aud` claim | No | `authenticated` |
| `APP_GROQ_API_KEY` | Groq API bearer key for LLM and Whisper STT | Yes (AI turns) | `None` (missing key fails fast with `HTTP 503`) |
| `APP_GROQ_LLM_MODEL` | Model for rubric extraction, Student AI, Judge, and edge synthesis | No | Code default `llama-3.3-70b-versatile`; set `openai/gpt-oss-120b` on Groq free tier |
| `APP_GROQ_DIRECTOR_MODEL` | Fast model for Silent Director and prior-node catalog selector | No | Code default `llama-3.1-8b-instant`; set `openai/gpt-oss-20b` or `openai/gpt-oss-120b` on Groq free tier |
| `APP_GROQ_STT_MODEL` | Speech-to-text model for voice turns | No | `whisper-large-v3-turbo` |
| `APP_JINA_READER_BASE_URL` | Base URL for public article Markdown extraction | No | `https://r.jina.ai` |
| `APP_AI_RATE_LIMIT_REQUESTS` | Max AI-backed requests per principal per window | No | `20` |
| `APP_AI_RATE_LIMIT_WINDOW_SECONDS` | Sliding window duration in seconds | No | `60` |
| `VITE_SUPABASE_URL` | Supabase project URL for `@supabase/supabase-js` | Yes (Browser) | Must match `APP_SUPABASE_URL` |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | Public Supabase client key (never place service-role keys in `VITE_*`) | Yes (Browser) | Empty disables sign-in UI |
| `VITE_API_BASE_URL` | Frontend API base path | No | `/api/v1` |

## API Overview

All routes are mounted under `/api/v1`. Every endpoint except `/health/*` requires `Authorization: Bearer <supabase_jwt>` and returns RFC 9457 `application/problem+json` error payloads with an `X-Request-ID` header.

| Domain | Method and Route | Description | Auth / Rate Limit |
|---|---|---|---|
| Health | `GET /api/v1/health/live` | Process liveness check | Public |
| Health | `GET /api/v1/health/ready` | PostgreSQL readiness probe (`SELECT 1`) | Public |
| Sources | `GET /api/v1/sources/curated` | List pre-seeded articles (optional `?domain=`) | JWT |
| Sources | `POST /api/v1/sources` | Ingest URL (Jina Reader) or raw Markdown + extract hidden rubric | JWT + AI limit |
| Sources | `GET /api/v1/sources` | List user-owned sources (`?limit=&offset=`) | JWT |
| Sources | `GET /api/v1/sources/{source_id}` | Retrieve curated or owned source Markdown | JWT |
| Sources | `DELETE /api/v1/sources/{source_id}` | Delete user-owned source | JWT |
| Sessions | `POST /api/v1/sessions` | Start session (with catalog matching & resumed pillar seeding) | JWT |
| Sessions | `GET /api/v1/sessions` | List user's sessions (`?limit=&offset=`) | JWT |
| Sessions | `GET /api/v1/sessions/profile` | Compute real-time SQL `VaultTelemetryResponse` | JWT |
| Sessions | `GET /api/v1/sessions/{session_id}` | Retrieve session transcript, blind counts, hooks, and debrief | JWT |
| Sessions | `POST /api/v1/sessions/{session_id}/turns` | Submit text explanation to Silent Director + Student AI | JWT + AI limit |
| Sessions | `POST /api/v1/sessions/{session_id}/voice-turns` | Upload audio (`multipart/form-data`), transcribe via Whisper, run turn | JWT + AI limit |
| Sessions | `POST /api/v1/sessions/{session_id}/nudge` | Prompt Student AI on an unaddressed neutral `topic_hook` | JWT + AI limit |
| Sessions | `POST /api/v1/sessions/{session_id}/evaluate` | Atomically verify transcript against hidden rubric and update graph | JWT + AI limit |
| Graph | `GET /api/v1/graph` | Retrieve personal nodes, edges, stats, and telemetry (`?status=&domain=`) | JWT |
| Graph | `GET /api/v1/graph/nodes/{node_id}` | Retrieve node detail and connected edges via recursive CTE | JWT |

Full OpenAPI definitions are maintained in [frontend/openapi/openapi.json](frontend/openapi/openapi.json) and verified against `create_app().openapi()` by [test_openapi_contract.py](backend/tests/unit/test_openapi_contract.py).

## Testing and Quality Assurance

Run the full cross-platform verification gate from the repository root:

```powershell
python scripts/check.py
```

`scripts/check.py` executes 8 sequential checks and stops on the first failure (and fails if `CI` is set and any pytest tests are skipped):

1. `uv run --locked pytest --cov=app --cov-report=term-missing` (unit tests, deterministic JWKS/JWT tests, OpenAPI drift check, and PostgreSQL integration/E2E tests using mocked HTTPX transports for Groq and Jina Reader)
2. `uv run --locked ruff check .`
3. `uv run --locked ruff format --check .`
4. `uv run --locked pyright` (strict mode over `app/` and `scripts/`)
5. `pnpm typecheck` (`tsc -b`)
6. `pnpm format:check` (`prettier --check .`)
7. `pnpm test:run` (`vitest run`)
8. `pnpm build` (`tsc -b && vite build`)

### Running Migration Drift and Suite Checks Manually

**PowerShell (`backend/`):**
```powershell
Set-Location backend
$env:APP_DATABASE_URL = "postgresql+asyncpg://starter:starter@localhost:5432/starter_test"
$env:APP_TEST_DATABASE_URL = $env:APP_DATABASE_URL
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --cov=app --cov-report=term-missing
```

**Bash (`backend/`):**
```bash
cd backend
export APP_DATABASE_URL="postgresql+asyncpg://starter:starter@localhost:5432/starter_test"
export APP_TEST_DATABASE_URL="$APP_DATABASE_URL"
uv run --locked alembic upgrade head
uv run --locked alembic check
uv run --locked pytest --cov=app --cov-report=term-missing
```

### Continuous Integration

[.github/workflows/ci.yml](.github/workflows/ci.yml) runs on pull requests, pushes to `main`, manual dispatch, and a weekly schedule:
- **Backend:** Fresh `postgres:17.4` service, `alembic upgrade head`, `alembic check`, `pytest` with coverage, `ruff check`, `ruff format --check`, `pyright`.
- **Frontend:** `pnpm install --frozen-lockfile`, `pnpm typecheck`, `pnpm format:check`, `pnpm test:run`, `pnpm build`.
- **Security:** `pip-audit --strict`, `pnpm audit --audit-level high`, and `gitleaks` full-history secret scanning.

## Limitations and Planned Work

- **Single-process rate limiting:** `SlidingWindowRateLimiter` (`backend/app/core/rate_limit.py`) stores sliding windows in process memory (`app.state.ai_rate_limiter`); multi-replica deployments will require shared rate-limit storage (e.g., Redis or an API gateway).
- **Catalog selection scale:** `select_relevant_prior_nodes` passes up to 150 `grounded`/`synthesized` node summaries to the director model rather than running vector similarity search.
- **Deployment and browser E2E:** Production container/hosting baselines ([backend/Dockerfile](backend/Dockerfile), [frontend/vercel.json](frontend/vercel.json), and transaction-pooler detection in [session.py](backend/app/infrastructure/database/session.py)) are included alongside [compose.yaml](compose.yaml) (local PostgreSQL), while automated Playwright/`axe-core` browser tests are not yet implemented.
- **Planned developer tooling:** Per [docs/CAPABILITIES.md](docs/CAPABILITIES.md), `Import Linter`, `ESLint`, `Playwright`, `axe-core`, and automated `openapi-typescript` / `openapi-fetch` client generation (`pnpm gen:api`) are documented in architecture standards as planned rather than installed.
- **License:** No `LICENSE` file is currently present in the repository.

## Documentation References

- [Product Requirements Document](docs/PRD.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Architecture Decision Records](docs/DECISIONS.md)
- [API Standards](docs/API.md)
- [Database Standards](docs/DATABASE.md)
- [Testing Standards](docs/TESTING.md)
- [Capabilities Matrix](docs/CAPABILITIES.md)
- [Project Progress and Handoff](docs/PROGRESS.md)
