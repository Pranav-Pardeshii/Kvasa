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