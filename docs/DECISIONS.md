# Architecture Decision Records (ADRs)

**Status:** Authoritative decision history  
**Purpose:** Record significant architectural, technical and engineering decisions, their rationale, alternatives and consequences.

> This document maintains the decision history for the starter template. It is not a replacement for detailed technical documentation. Implementation rules belong in their respective documentation files.

## 1. Why This Document Exists

The purpose of this document is to:

- Preserve the reasoning behind important technical choices.
- Prevent coding agents from repeatedly reconsidering settled decisions.
- Make architectural trade-offs explicit.
- Provide context for future maintainers.
- Track decisions that are changed or superseded.
- Prevent undocumented architectural changes.

Decisions should be based on project requirements, maintainability, correctness, security and operational complexity rather than technology popularity.

## 2. Decision-Making Rules

### 2.1 When to Record a Decision

Record a decision when it significantly affects:

- System architecture.
- Technology selection.
- Module boundaries.
- Database design and persistence strategy.
- Authentication and authorization.
- API contracts.
- Security architecture.
- Deployment and infrastructure.
- Testing strategy.
- Design-system architecture.
- Developer and coding-agent workflows.

Routine implementation choices do not need an ADR.

Examples that generally do not need an ADR:

- Renaming a local variable.
- Adding a small helper function.
- Fixing a typo.
- Choosing the internal name of a component.
- Implementing a feature using an already approved pattern.

### 2.2 Decision Requirements

Before introducing a significant architectural change:

1. Identify the problem or requirement.
2. Inspect the current architecture and relevant documentation.
3. Consider reasonable alternatives.
4. Evaluate complexity, maintainability, security and operational consequences.
5. Select the strongest option.
6. Record the decision and its rationale.
7. Update affected technical documentation.

Do not introduce an architectural change merely because a library or pattern is available.

### 2.3 Decision Authority

Coding agents may recommend architectural changes and explain their trade-offs.

However:

- Agents must not silently override accepted architectural decisions.
- Significant changes require explicit user approval.
- Security-critical changes must include a clear explanation of their consequences.
- Approved changes must be reflected in this document and relevant technical documentation.

A decision already recorded as accepted is the default until it is explicitly superseded.

### 2.4 Decision Records Are Not Implementation Logs

Do not record every implementation task or code modification here.

Use:

- `DECISIONS.md` for significant decisions and their rationale.
- `PROGRESS.md` for current implementation state and handoff information.
- `ARCHITECTURE.md` and other technical documents for current engineering rules.

## 3. Decision Statuses

Each decision must have one of these statuses:

| Status | Meaning |
|---|---|
| Proposed | Under consideration; not yet approved |
| Accepted | Approved and currently authoritative |
| Rejected | Considered but not selected |
| Superseded | Replaced by a newer accepted decision |
| Deprecated | No longer recommended, but retained for historical context |

Do not delete superseded decisions. Preserve their history and link them to the decision that replaced them.

## 4. Decision Record Format

Use the following format for new decisions:

```markdown
## ADR-XXX: Decision title

- **Status:** Proposed / Accepted / Rejected / Superseded / Deprecated
- **Date:** YYYY-MM-DD
- **Decision owners:** Project owner
- **Related documents:** Relevant documentation links

### Context

What problem or requirement requires a decision?

### Decision

What approach was selected?

### Alternatives Considered

What reasonable alternatives were evaluated?

### Rationale

Why is the selected option stronger for the project's requirements?

### Consequences

What are the benefits, limitations, trade-offs and maintenance implications?

### Implementation Requirements

What changes or constraints must be followed to implement this decision?
```

### Record Numbering

- Use sequential IDs: `ADR-001`, `ADR-002`, etc.
- Never reuse an ID.
- Preserve the original record when a decision is superseded.
- Link the replacement ADR to the earlier record.

## 5. Accepted Baseline Decisions

The following decisions establish the current technical direction of the starter template.

### ADR-001: Use a Feature-First Modular Monolith

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `ARCHITECTURE.md`

#### Context

The template must support projects that grow in complexity without introducing the operational burden of microservices.

A purely layer-first structure can scatter the implementation of one feature across global router, service, repository and model directories.

#### Decision

Use a feature-first modular monolith.

Organize the backend around business modules, with each module owning its relevant routes, schemas, services, repositories, models and domain logic.

Keep cross-cutting infrastructure separate.

#### Alternatives Considered

- Layer-first monolith.
- Microservices.
- Strict Clean Architecture with extensive abstraction layers.

#### Rationale

Feature ownership makes business capabilities easier to understand and maintain. A modular monolith provides clear boundaries without introducing distributed-system complexity.

#### Consequences

- Features remain grouped by business responsibility.
- Module dependencies require deliberate control.
- Cross-feature communication must avoid internal implementation coupling.
- Microservices remain a possible future evolution, not the starting point.

---

### ADR-002: Use React, Vite and TypeScript for the Frontend

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `ARCHITECTURE.md`, `DESIGN.md`, `TESTING.md`

#### Context

The template needs a modern frontend setup with fast development, strong typing and a maintainable component architecture.

#### Decision

Use:

- React.
- Vite.
- TypeScript with strict mode.
- Tailwind CSS.
- React Router.
- TanStack Query.
- React Hook Form.
- Zod.
- shadcn/ui.
- Lucide React.
- Prettier for frontend code formatting.

Additional libraries must have a concrete purpose.

#### Alternatives Considered

- Next.js.
- Plain JavaScript with React.
- Other frontend frameworks.

#### Rationale

React with Vite provides a straightforward client-side application architecture and fast development workflow without requiring server-rendering infrastructure for projects that do not need it.

#### Consequences

- Projects requiring server-side rendering, server components or framework-specific backend capabilities may need a different frontend architecture.
- Client-side route protection must be backed by server-side authorization.
- TypeScript strictness is part of the baseline rather than an optional enhancement.

---

### ADR-003: Use FastAPI and Python for the Backend

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `ARCHITECTURE.md`, `DATABASE.md`, `API.md`

#### Context

The template must support API-driven applications, asynchronous I/O, structured validation and integrations with data and AI ecosystems.

#### Decision

Use:

- Python.
- FastAPI.
- Pydantic v2.
- pydantic-settings.
- uv for dependency and environment management.
- Ruff for linting and formatting.
- Pyright for static type checking.

#### Rationale

FastAPI provides a typed API framework, asynchronous support and automatic OpenAPI generation. Python provides a broad ecosystem for data processing, automation and AI integrations.

#### Consequences

- Python code must follow consistent typing and linting standards.
- Async and synchronous code must not be mixed carelessly.
- Dependencies must be managed through the committed uv lockfile.
- Business logic should remain independent of FastAPI where practical.

---

### ADR-004: Use PostgreSQL with Async SQLAlchemy and Alembic

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `DATABASE.md`, `ARCHITECTURE.md`

#### Context

The template requires a reliable relational database, strong integrity constraints, migrations and asynchronous application access.

#### Decision

Use:

- PostgreSQL.
- SQLAlchemy 2.x async ORM.
- asyncpg.
- Alembic.
- A shared asynchronous engine and session factory.

#### Rationale

PostgreSQL offers mature relational features, constraints, indexing and JSONB support. SQLAlchemy provides a structured persistence layer, while Alembic manages schema evolution.

#### Consequences

- PostgreSQL is the default development and integration-test database.
- The production PostgreSQL provider is a per-project deployment decision; Supabase Auth does not require the application database to be Supabase Postgres.
- Database integration tests must verify actual PostgreSQL behavior.
- Migrations must be reviewed and version-controlled.
- Services own transaction boundaries.
- Each concurrent task must use an independent `AsyncSession`.

---

### ADR-005: Use Supabase Auth for Identity Management

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `ARCHITECTURE.md`, `API.md`

#### Context

The template needs authentication without requiring every project to implement password storage, sign-up, sign-in, token issuance and refresh-token management independently.

#### Decision

Use Supabase Auth as the default identity provider.

The React frontend uses the Supabase client. FastAPI independently verifies access tokens and enforces application authorization.

#### Rationale

This separates identity management from application business logic and reduces the amount of custom authentication infrastructure that must be maintained.

#### Consequences

- Supabase project configuration is required for authenticated applications.
- The validated JWT `sub` is an external identity subject; map it to an application-owned principal or store it as `auth_subject`/`owner_subject`.
- Do not assume the application's PostgreSQL database can reference `auth.users`. Only use that foreign key when the same Supabase database is deliberately selected.
- Backend authorization remains the application's responsibility.
- Application business roles must not be confused with Supabase's PostgreSQL role claim.
- No separate password or token-issuing implementation is introduced by default.
- Applications that require a different identity provider must record the deviation.

---

### ADR-006: Use OpenAPI as the API Contract Source of Truth

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `API.md`, `ARCHITECTURE.md`

#### Context

The frontend and backend must share accurate request and response contracts without maintaining duplicate TypeScript definitions manually.

#### Decision

Use FastAPI-generated OpenAPI specifications as the source of truth.

Generate frontend API types using `openapi-typescript` and consume them through `openapi-fetch`.

#### Rationale

Generated contracts reduce type drift and make backend API changes visible to frontend development and CI.

#### Consequences

- API request and response schemas must be explicitly defined.
- Generated TypeScript files must not be manually edited.
- API types must be regenerated when contracts change.
- CI must detect stale generated types.

---

### ADR-007: Use Impeccable as the Primary Design Quality Workflow

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `DESIGN.md`

#### Context

AI-assisted frontend development can produce visually generic interfaces, inconsistent component styling and unnecessary decorative patterns.

#### Decision

Use Impeccable as the primary ongoing design workflow and anti-slop quality tool.

Establish each application's visual identity before substantial UI implementation, record its design system and verify meaningful UI changes through browser inspection and design checks.

#### Alternatives Considered

- Rely solely on coding-agent instructions.
- Use Taste Skill as the mandatory ongoing design workflow.
- Introduce multiple competing design systems and frontend skills.

#### Rationale

A consistent design workflow separates initial visual direction from incremental feature development and provides repeatable design review tools.

#### Consequences

- Impeccable is part of the frontend development workflow.
- Reusable standards remain in `docs/DESIGN.md`; product-specific tokens belong in `.agents/context/DESIGN.md`.
- Automatic hooks must be verified rather than assumed.
- Manual detector and browser checks remain necessary when automation is unavailable.
- No universal visual theme is imposed across applications.
- Taste Skill and other art-direction skills may be used selectively, but must not override the approved design system.

---

### ADR-008: Use a Layered Testing and Quality Strategy

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `TESTING.md`, `DESIGN.md`

#### Context

Build success and superficial manual checks do not provide sufficient confidence in application correctness.

#### Decision

Adopt a layered testing strategy.

Default tools:

- Vitest.
- React Testing Library.
- pytest.
- pytest-asyncio.
- HTTPX.
- Playwright Test.
- axe-core.
- Ruff.
- Pyright.
- ESLint.
- TypeScript checks.

#### Rationale

Different testing layers identify different defects. Unit, integration, API, browser, accessibility and visual verification must complement one another.

#### Consequences

- Meaningful features require appropriate tests.
- PostgreSQL integration tests use PostgreSQL.
- Critical user journeys receive E2E coverage.
- Visual verification is required for meaningful UI changes.
- Coverage thresholds must be based on the implemented application and risk, not arbitrary targets.

---

### ADR-009: Use Documentation-First Agent Development

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `AGENTS.md`, `PRD.md`, `PROGRESS.md`

#### Context

AI coding agents can make incorrect product assumptions, invent requirements and begin implementation before understanding the application.

#### Decision

Every new application must have a project-specific PRD completed and reviewed before implementation begins.

Coding agents must read the applicable standing instructions and technical documentation, inspect the existing codebase and plan nontrivial changes before implementation.

#### Rationale

A reviewed product specification provides a stable source of product intent. Technical documents provide implementation constraints, while the agent workflow connects the two.

#### Consequences

- The cloned starter's `PRD.md` is a reusable fill-in template.
- Each new application receives its own project-specific PRD.
- Agents must identify unresolved requirements instead of silently inventing them.
- Significant changes to product scope require review.
- `PROGRESS.md` is used for concise handoffs between development sessions.

---

### ADR-010: Keep Optional Infrastructure Out of the Default Stack

- **Status:** Accepted
- **Date:** 2026-11-03
- **Decision owners:** Project owner
- **Related documents:** `ARCHITECTURE.md`, `DATABASE.md`

#### Context

A reusable starter can easily become bloated with caching systems, task queues, external services and abstractions that many applications never use.

#### Decision

Only include infrastructure justified by a real requirement.

Redis, Celery, additional workers, AI providers, email services, storage integrations and other optional components are introduced conditionally.

#### Rationale

Every dependency adds installation, configuration, security, maintenance and operational costs.

A smaller working foundation is preferable to a complex speculative architecture.

#### Consequences

- Optional integrations are not scaffolded automatically.
- Additional infrastructure requires a documented use case.
- The modular monolith remains the default deployment architecture.
- Future scaling decisions must be based on actual constraints.

---

### ADR-011: Removal of Reference Projects Module

- **Status:** Accepted
- **Date:** 2026-11-10
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `ARCHITECTURE.md`, `DATABASE.md`

#### Context

The project starter provided an example `projects` module (database models, repository, service, API router, frontend views) to illustrate modular monolith conventions and test fixtures. Kvasa is an open-source learn-by-teaching platform centered around Curated Feed, Source Ingestion, Hidden Rubrics, Teaching Sessions, and personal Knowledge Graphs. Retaining `projects` introduces dead code, schema ambiguity, and cognitive overhead for developers and AI agents.

#### Decision

Decommission and remove the reference `projects` module from both backend and frontend during Slice 1. All persistence, endpoints, schemas, and UI will be dedicated exclusively to Kvasa domain models (`sources`, `rubrics`, `teaching_sessions`, `session_turns`, `concept_nodes`, `concept_edges`, `user_profiles`).

#### Alternatives Considered

1. *Rename `projects` to `sources` in-place:* Rejected because Kvasa requires distinct relational entities with specific fields, hidden rubrics, and vector embeddings that differ fundamentally from the generic projects model.
2. *Retain `projects` alongside Kvasa models:* Rejected because unused example code causes confusion, increases maintenance burden, and bloats test runs.

#### Rationale

Removing dead code adheres to the principle of minimal necessary architecture (ADR-001, ADR-010). The codebase remains crisp and 100% aligned with the PRD.

#### Consequences

- Example project tests will be replaced by Kvasa domain tests.
- Database migrations will drop the reference `projects` table and establish Kvasa tables.
- Zero orphaned code remains in the repository.

#### Implementation Requirements

Remove backend `app/modules/projects/`, its router mount in `app/api/v1/router.py`, migration references, and frontend project components in Slice 1.

---

### ADR-012: Groq LLM & Whisper STT Integration via Native HTTPX

- **Status:** Accepted
- **Date:** 2026-11-10
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `ARCHITECTURE.md`, `API.md`

#### Context

Kvasa requires low-latency LLM inference for natural, conversational dialogue with the Student AI, analytical capability for the Judge Agent, and fast speech-to-text (STT) for voice teaching turns. Complex orchestration frameworks (LangChain, LlamaIndex, CrewAI) introduce massive dependency bloat, fragile abstractions, and difficult async debugging.

#### Decision

Directly integrate with the Groq API using native asynchronous HTTP client (`httpx.AsyncClient`).
- **Student AI:** `llama-3.3-70b-versatile` with low temperature and strict epistemic isolation system prompts.
- **Judge Agent:** `llama-3.3-70b-versatile` with JSON schema enforcement for rubric scoring.
- **Voice STT:** `whisper-large-v3-turbo` via Groq's audio transcriptions endpoint.

#### Alternatives Considered

1. *Heavy LLM Frameworks (LangChain / LlamaIndex):* Rejected due to unnecessary dependency overhead, brittle interfaces, and vendor abstraction lock-in.
2. *Official Groq Python SDK:* Considered, but `httpx` is already part of the FastAPI / backend core stack, eliminating the need for an extra client dependency and providing full control over timeouts, retries, and test mocking via `respx`.
3. *Browser Web Speech API for STT:* Rejected as the primary STT solution due to browser inconsistency, lack of server-side validation, and poor domain-specific accuracy.

#### Rationale

Groq provides near-instantaneous inference speeds (hundreds of tokens per second), which is vital for the feeling of an interactive dialogue with a student. Using standard `httpx` keeps dependencies lean (adhering to ADR-010) and ensures testability without live API calls.

#### Consequences

- Requires `APP_GROQ_API_KEY` in environment configuration (with optional `APP_GROQ_LLM_MODEL` and `APP_GROQ_STT_MODEL` overrides).
- Production code fails fast with `GroqServiceError` (HTTP 503 Service Unavailable) when `APP_GROQ_API_KEY` is missing or upstream Groq calls fail; hardcoded fake fallback responses are strictly prohibited in production.
- Voice audio can be submitted directly as `multipart/form-data` and transcribed in milliseconds.
- Testing mocks HTTP responses via `httpx.AsyncBaseTransport` / `httpx.MockTransport` in `backend/tests/` rather than production fallback code.

#### Implementation Requirements

Implement a dedicated `GroqClient` in `backend/app/infrastructure/` with asynchronous methods for completions and transcriptions, raising typed `GroqServiceError` on configuration, network, or upstream errors.

---

### ADR-013: Jina Reader & Curated Feed Ingestion Architecture

- **Status:** Accepted
- **Date:** 2026-11-10
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `API.md`

#### Context

Users need to learn from diverse articles, essays, and web documents. Traditional web scraping using BeautifulSoup or Playwright is resource-intensive, fragile against complex JavaScript SPAs, and often fails on anti-bot protections. Additionally, users need immediate access to high-value learning material without needing to find and copy external URLs.

#### Decision

1. Utilize Jina Reader (`https://r.jina.ai/<url>`) via HTTP GET to extract clean, standardized Markdown from public web URLs.
2. Validate extracted content length and structure before saving.
3. Provide a first-class raw Markdown + Title fallback in the API and UI when a URL is behind a hard paywall or Jina is unreachable.
4. Provide a pre-seeded, built-in Curated Reader Feed covering 5 core intellectual domains: tech, science, psychology, economics, and philosophy.

#### Alternatives Considered

1. *Local Headless Browser Scraping (Playwright/Puppeteer):* Rejected due to high memory footprint, binary dependencies, slow execution, and complex bot-detection bypass maintenance.
2. *Third-Party Paid Extraction APIs (Diffbot, Firecrawl):* Rejected in favor of Jina Reader's open proxy endpoint with fallback to manual paste, avoiding mandatory recurring subscription requirements.

#### Rationale

Jina Reader converts arbitrary web pages into clean, LLM-ready markdown in a single HTTP request without local headless browser overhead. The manual paste fallback ensures 100% resilience.

#### Consequences

- Backend requires outward HTTP access to `r.jina.ai` for URL ingestion.
- Clear error handling is required to guide users to the manual paste fallback when URL extraction fails.
- Curated feed articles provide instant zero-friction onboarding for new users.

#### Implementation Requirements

Create `SourceIngestionService` supporting both URL extraction and raw markdown submission, with seeded curated feed data.

---

### ADR-014: PostgreSQL JSONB Feature Vectors, Recursive CTE Graph Traversal & LLM Semantic Edge Synthesis

- **Status:** Superseded (JSONB SHA-256 feature vectors and percentage `mastery_score` superseded by `ADR-016`; Recursive CTE graph traversal and LLM edge synthesis retained)
- **Date:** 2026-11-10 (Updated 2026-11-14; Superseded 2026-11-28)
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `DATABASE.md`, `ARCHITECTURE.md`

#### Context

Kvasa requires an interactive personal Knowledge Graph showing conceptual nodes, their mastery states (`mastered`, `partial`, `misconception`), and semantic relationship edges explaining how concepts connect. While graph databases like Neo4j specialize in graph queries, adding Neo4j introduces a second database cluster, separate driver dependencies, authentication management, and synchronization headaches. Furthermore, requiring compiled C-extensions like `pgvector` complicates zero-dependency PostgreSQL hosting across heterogeneous local, container, and cloud environments.

#### Decision

Store the Knowledge Graph directly in standard PostgreSQL using a hybrid relational, `JSONB`, and LLM approach:
1. **Relational schema:** `concept_nodes` (with status, mastery score, summary, domain, and `JSONB` L2-normalized semantic feature vectors) and `concept_edges` (storing `source_node_id`, `target_node_id`, `relation_type`, `explanation`, and `weight`).
2. **Semantic Edge Discovery:** Utilize L2-normalized feature vectors stored in PostgreSQL `JSONB` columns with cosine similarity candidate pre-filtering, feeding the top candidate concepts into Groq LLM (`synthesize_graph_connections`) for semantic edge synthesis, causal explanation generation, and relationship typing (`extends`, `analogous_to`, `contrasts_with`, `prerequisite_for`).
3. **Graph Traversal:** Utilize standard PostgreSQL Recursive Common Table Expressions (`WITH RECURSIVE` via SQLAlchemy `select(...).cte(recursive=True)`) for multi-hop graph queries and connected neighborhood subgraph traversals.

#### Alternatives Considered

1. *Dedicated Graph Database (Neo4j / Memgraph):* Rejected per ADR-010 (Keep Optional Infrastructure Out of the Default Stack). Introduces operational complexity disproportionate to single-user graph query needs.
2. *Compiled pgvector Extension:* Rejected for default environments to eliminate C-extension compilation dependencies and ensure 100% portable PostgreSQL runtime behavior across all managed PostgreSQL providers and Docker images.
3. *Client-Side Only Graph:* Storing no graph structure on the server and computing edges on the fly in the frontend. Rejected because server-side retrieval of existing concepts is necessary to ground the Student AI and discover cross-session semantic edges.

#### Rationale

PostgreSQL with `JSONB` L2-normalized feature vectors, Recursive CTE graph traversal, and Groq LLM edge synthesis provides transactional guarantees, unified backups, native Supabase/standard PostgreSQL compatibility, and zero extra extensions or infrastructure dependencies. Single-user concept graphs perform blazingly fast with standard PostgreSQL indexes and Recursive CTE queries.

#### Consequences

- Standard PostgreSQL with zero non-standard extensions required.
- Single point of backup and migration management via Alembic.
- Multi-hop traversal implemented cleanly via SQLAlchemy recursive CTEs.
- Zero additional database infrastructure required.

#### Implementation Requirements

Create Alembic migrations defining `concept_nodes` (with `JSONB` `embedding` column) and `concept_edges` with foreign key cascades and ownership indexes, with `KnowledgeGraphRepository` implementing recursive CTE queries.

---

### ADR-015: Pillar-Based Incremental Mastery & Silent Coverage Tracking

- **Status:** Superseded by `ADR-016` (1-Concept-Node-per-Source and high-water pillar verification retained; parallel blind progress check, percentage grading, and anti-farming XP superseded by `ADR-016`)
- **Date:** 2026-11-18 (Superseded 2026-11-28)
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `DATABASE.md`, `ARCHITECTURE.md`

#### Context

In Kvasa, users learn complex topics by explaining them to an epistemically isolated Student AI. Previously, learning was treated as an all-or-nothing session: either the user mastered the entire topic in a single session, or the concept remained `partial` without incremental persistence. Additionally, users often found that Student AI could enter repetitive Socratic loops asking about mechanisms already explained, or fail to guide users to finite closure.

Two architectural models were evaluated for granular mastery:
- **Path A (Per-Turn / Sub-Pillar Graph Nodes):** Minting a new graph node for every turn or every sub-pillar explanation.
- **Path B (Pillar-Based Incremental Mastery on 1 Concept Node = 1 Source/Topic):** Keeping `1 Concept Node = 1 Topic/Source` while tracking discrete rubric `core_concepts` pillars (indices 0..N-1) across sessions.

#### Decision

Adopt **Path B**: Retain `1 Concept Node = 1 Topic/Source` in the Knowledge Graph, tracking incremental pillar mastery through discrete rubric `core_concepts` pillars across sessions:
1. **1 Concept Node = 1 Topic/Source:** Avoid graph fragmentation and "hairball" node explosion. Each source article maps to exactly one concept node per user.
2. **Silent Coverage Tracking (`X / N`):** During active teaching sessions, the backend evaluates rubric pillar coverage concurrently with student dialogue turns, exposing only a blind count `covered_pillars_count` and `total_pillars` (`X / N`) to the client. Unmastered rubric text is strictly concealed from the client and Student AI to prevent mid-chat spoilers.
3. **Discrete Pillar Verdicts & High-Water Incremental Union:** The Judge Agent returns structured per-pillar verdicts (`mastered`, `partial`, `missed`). A concept node tracks `mastered_pillar_indices` as a high-water union across sessions. When all `N / N` pillars are mastered, the node transitions to `status = "mastered"`.
4. **Anti-Farming XP:** XP is awarded proportional to newly mastered pillars in a session (`35` XP per newly mastered pillar + `50` XP first-time completion bonus, with `15` XP baseline participation for sincere non-advancing sessions), eliminating repetitive XP farming.
5. **Anti-Repetition & Finite Closure Student AI:** The Student AI enforces an Anti-Repetition Rule (never re-asking mechanisms clearly explained in conversation history), Voice STT Tolerance (forgiving phonetic speech-to-text distortions), and Finite Closure (transitioning to `ready_for_evaluation` after 3-4 substantive plain-language turns).

#### Alternatives Considered

1. *Path A (Sub-Node Graph Fragmentation):* Rejected because minting multiple sub-nodes per topic clutters the visual knowledge graph, fragments semantic edge discovery, and complicates domain-level comprehension.
2. *Exposing Rubric Checklist Mid-Session:* Rejected because giving learners a visible checklist of ground-truth concepts acts as an epistemic spoiler, destroying the Feynman learning dynamic by prompting users to regurgitate rubric keywords rather than articulating mental models.

#### Rationale

Path B preserves a pristine, high-signal Knowledge Graph while enabling multi-session incremental learning, robust anti-loop dialogue behavior, and fair progression mechanics.

#### Consequences

- Database schema adds `covered_pillar_indices`, `total_pillars`, and `pillar_verdicts` to `teaching_sessions`, and `mastered_pillar_indices` and `total_pillars` to `concept_nodes`.
- Student AI prompt and turn processing incorporate anti-repetition rules, STT phonetic tolerance, and finite closure.
- Public cross-module contracts provide silent pillar inspection and mastery progress tracking without violating module boundaries or epistemic isolation.

#### Implementation Requirements

Create Alembic migration `0007_pillar_mastery.py`, update `TeachingSession` and `ConceptNode` models, enhance `prompts.py` and `GroqClient`, and update `SessionService` and `KnowledgeGraphService`.

---

### ADR-016: Obsidian + Feynman Epistemic Verification, Silent Director Pipeline & Catalog Concept Selection

- **Status:** Accepted
- **Date:** 2026-11-28
- **Decision owners:** Project owner
- **Related documents:** `PRD.md`, `DATABASE.md`, `ARCHITECTURE.md`
- **Supersedes:** Percentage scoring, XP/Level/Streak mechanics, parallel `check_pillar_progress`, and SHA-256 JSONB embeddings from `ADR-014` and `ADR-015`

#### Context

Percentage sub-scores (`0-100`), XP/Level/Streak badges, and parallel blind progress checks introduced gamification noise and split-brain mastery logic across modules. Furthermore, 64-dimensional SHA-256 feature hashing (`compute_semantic_embedding`) did not capture genuine conceptual similarity, and resumed sessions risked penalizing learners for pillars already verified earlier.

#### Decision

1. **Zero-Percentage Epistemic Verification:** Eliminate all `0-100` numeric scores, XP, levels, streaks, and the `user_profiles` table. Replace them with per-mechanism verdicts (`solid`, `shaky`, `untouched`, `previously_verified` with verbatim `evidence_quote` and `gap_note`), 3 binary epistemic gates (`misconception_caught`, `unresolved_jargon`, `stress_test_passed`), and real-time SQL-computed `VaultTelemetryResponse`.
2. **4-Tier Knowledge Graph Lifecycle:** Govern all concept nodes through a single authoritative `determine_node_status()` function (`misaligned` -> `forming` -> `grounded` -> `synthesized`), with retroactive `"synthesized"` promotion when a learner coherently bridges a prior `"grounded"` node.
3. **Sequential Silent Director -> Student AI Pipeline:** Replace parallel `check_pillar_progress` with a sequential Silent Director (`llama-3.1-8b-instant`) -> Epistemically Isolated Student AI (`llama-3.3-70b-versatile`) pipeline backed by deterministic Python guardrails (turn ceiling, 2-probe stall escape, mandatory stress-test, high-water pillar merge, and neutral `topic_hooks` for zero-spoiler Pre-Flight Checkpoints and `POST /api/v1/sessions/{session_id}/nudge`).
4. **Semantic Catalog Selection:** Replace SHA-256 feature hashing and `LIMIT 5` recency queries with `select_relevant_prior_nodes()` (`llama-3.1-8b-instant`) over up to 150 `grounded`/`synthesized` node summaries, returning `[]` when no genuine connection exists.

#### Alternatives Considered

1. *Retaining numeric scores alongside verdicts:* Rejected because arbitrary percentages encourage score-chasing rather than causal understanding.
2. *Installing `pgvector`:* Rejected per `ADR-010` and `ADR-014` portability goals; LLM catalog selection over concise summaries requires zero PostgreSQL C-extensions.

#### Rationale

Separating pedagogical direction from the epistemically isolated Student AI ensures natural Socratic resistance without leaking rubric answers, while binary epistemic gates and evidence quotes provide honest, actionable verification.

#### Consequences

- Migration `0008_epistemic_verification.py` drops `user_profiles`, percentage/XP columns, and `embedding`, and adds `topic_hooks`, `pillar_states`, epistemic gate columns, and `verified_pillar_indices`.
- All UI surfaces use Obsidian + Feynman semantics (`Grounded`, `Synthesized`, `Forming`, `Misaligned`, `Solid`, segmented SVG rings) with zero percentage gauges or XP bars.

#### Implementation Requirements

Implement `0008_epistemic_verification.py`, update `GroqClient`, `SessionService`, `KnowledgeGraphService`, `sources`, OpenAPI snapshot, and frontend components.

---

## 6. Superseding Existing Decisions

Never silently overwrite an accepted decision.

When an accepted decision needs to change:

1. Create a new ADR with the next sequential identifier.
2. Explain the limitation or new requirement.
3. Document the alternatives considered.
4. Record the new decision and its consequences.
5. Update the old ADR status to `Superseded`.
6. Link the old ADR to its replacement.
7. Update the applicable technical documentation.
8. Review affected code and tests.

A change to a library version or minor dependency should not automatically create a new ADR unless it changes a significant architectural commitment.

## 7. Reviewing Decisions

Review an accepted decision when:

- Product requirements change substantially.
- A technology reaches a meaningful limitation.
- Security requirements change.
- Operational constraints expose a design problem.
- A dependency is no longer maintained or suitable.
- A simpler or materially stronger alternative emerges.

Do not reopen decisions merely because another tool is trending or an agent prefers a different implementation style.

Decisions are stable defaults, not permanent laws. They can change when evidence justifies changing them.

## 8. Adding a New Decision

Copy the following template and append a new record using the next available ID.

```markdown
## ADR-XXX: Decision title

- **Status:** Proposed
- **Date:** YYYY-MM-DD
- **Decision owners:** Project owner
- **Related documents:** Relevant documents

### Context

Describe the problem.

### Decision

Describe the selected approach.

### Alternatives Considered

List reasonable alternatives.

### Rationale

Explain why this approach is preferred.

### Consequences

Describe benefits, trade-offs and limitations.

### Implementation Requirements

List the necessary implementation and documentation changes.
```

## 9. Related Documentation

- `PRD.md` — Project-specific product requirements.
- `AGENTS.md` — Coding-agent instructions and workflow.
- `ARCHITECTURE.md` — System architecture and module boundaries.
- `DATABASE.md` — Database implementation standards.
- `API.md` — API contracts and conventions.
- `DESIGN.md` — Design-system and frontend standards.
- `TESTING.md` — Testing and quality gates.
- `PROGRESS.md` — Current development state and handoff information.