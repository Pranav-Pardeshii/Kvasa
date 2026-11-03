# Architecture

**Status:** Authoritative default architecture  
**Architectural style:** Feature-first modular monolith  
**Purpose:** Define the default system architecture, module boundaries, dependency rules and infrastructure conventions for projects created from this starter.

> This document defines the default architecture, not mandatory features. Projects may add, remove or adapt components when justified by their requirements. Any significant deviation must be recorded in `DECISIONS.md`.

## 1. Architectural Goals

The architecture must:

- Support rapid development without sacrificing maintainability.
- Keep features modular and independently understandable.
- Enforce clear separation between HTTP handling, business logic and persistence.
- Prevent circular dependencies and tightly coupled modules.
- Support AI-assisted development without allowing agents to invent arbitrary architectural patterns.
- Avoid unnecessary abstractions, infrastructure and dependencies.
- Remain deployable as a straightforward application without requiring microservices.

## 2. Architectural Style

Use a **feature-first modular monolith**.

The application is deployed as a frontend and backend, with the backend initially running as a single FastAPI application connected to PostgreSQL.

Features are organized by business capability rather than scattering all routers, services and repositories into global directories.

Each module owns its functionality, while shared infrastructure remains outside individual modules.

Microservices are explicitly not the default architecture. Extract a service only when there is a demonstrated operational or organizational reason.

## 3. High-Level System Architecture

```text
┌──────────────────────────────────────┐
│           React + Vite                │
│                                      │
│  Pages → Features → Shared UI        │
│                  → API Client        │
│                  → Supabase Client   │
└──────────────┬───────────────────────┘
               │ HTTPS + Bearer JWT
               ▼
┌──────────────────────────────────────┐
│              FastAPI                 │
│                                      │
│  API Router                          │
│      ↓                               │
│  Dependencies / Authentication       │
│      ↓                               │
│  Feature Services                    │
│      ↓                               │
│  Repositories / Domain Logic         │
│      ↓                               │
│  Infrastructure Adapters             │
└──────────────┬───────────────────────┘
               │
       ┌───────┴────────┐
       ▼                ▼
┌──────────────┐  ┌──────────────────┐
│ PostgreSQL   │  │ External Services│
│              │  │                  │
│ SQLAlchemy   │  │ AI, Email,       │
│ Alembic      │  │ Storage, etc.    │
└──────────────┘  └──────────────────┘

          Supabase Auth
        Identity Provider
```

The frontend communicates directly with the FastAPI backend. Vite's development proxy may be used locally, but it is not a production authentication or security boundary.

## 4. Backend Architecture

### 4.1 Directory Structure

```text
backend/
├── app/
│   ├── main.py
│   │
│   ├── core/
│   │   ├── config.py
│   │   ├── exceptions.py
│   │   ├── logging.py
│   │   └── middleware.py
│   │
│   ├── api/
│   │   ├── schemas.py
│   │   └── v1/
│   │       ├── router.py
│   │       └── deps.py
│   │
│   ├── modules/
│   │   ├── users/
│   │   │   ├── public.py
│   │   │   ├── router.py
│   │   │   ├── schemas.py
│   │   │   ├── service.py
│   │   │   ├── repository.py
│   │   │   ├── models.py
│   │   │   └── domain/
│   │   │
│   │   └── projects/
│   │       ├── public.py
│   │       ├── router.py
│   │       ├── schemas.py
│   │       ├── service.py
│   │       ├── repository.py
│   │       ├── models.py
│   │       └── domain/
│   │
│   └── infrastructure/
│       ├── database/
│       │   ├── session.py
│       │   ├── base.py
│       │   └── model_registry.py
│       │
│       ├── auth/
│       │   └── supabase.py
│       │
│       └── integrations/
│           ├── ai/
│           ├── email/
│           └── storage/
│
├── migrations/
├── tests/
│   ├── conftest.py
│   ├── unit/
│   └── integration/
│
├── scripts/
├── pyproject.toml
├── uv.lock
├── alembic.ini
└── Dockerfile
```

**Important:** This is the target structure, not an instruction to create every directory immediately. Add files and directories when functionality requires them. Do not create empty placeholder modules.

### 4.2 Directory Responsibilities

| Component | Responsibility |
|---|---|
| `main.py` | Application creation, lifespan and top-level registration |
| `core/` | Cross-cutting application configuration, exceptions and logging |
| `api/` | Shared API schemas, versioning, router aggregation and global dependencies |
| `modules/` | Business features and their internal components |
| `infrastructure/` | Database connections and external service adapters |
| `migrations/` | Alembic database migrations |
| `tests/` | Automated tests |
| `scripts/` | Seeders, CLI utilities and operational scripts |

### 4.3 Feature Module Responsibilities

A feature module may contain:

| File or directory | Responsibility |
|---|---|
| `public.py` | Deliberate public interface for cross-feature use; export only stable application-level operations or types |
| `router.py` | HTTP endpoints and request handling |
| `schemas.py` | Pydantic request and response models |
| `service.py` | Use cases, business orchestration and transaction boundaries |
| `repository.py` | Database queries and persistence operations |
| `models.py` | SQLAlchemy ORM models owned by the feature |
| `domain/` | Pure business rules when domain complexity warrants a separate layer |

Not every feature needs every file. Keep simple features simple.

## 5. Dependency Rules

The intended dependency flow is:

```text
API Router
    ↓
Feature Service
    ├── Repository
    ├── Domain Logic
    └── External Integration Interfaces
             ↓
       Infrastructure Adapters
```

Enforce these rules:

1. Routers handle HTTP concerns and delegate use cases to services.
2. Services own business operations and transaction boundaries.
3. Repositories handle persistence, not business decisions.
4. Domain logic must remain independent of FastAPI, SQLAlchemy and external I/O.
5. Infrastructure adapters implement external communication.
6. `main.py` acts as the composition root, wiring application components together.
7. Feature modules must not import one another's internal implementation details.
8. Shared code must not import feature modules.
9. Circular dependencies are prohibited.
10. Each feature exposes deliberate cross-feature contracts through its `public.py` module (or a documented package-level public API).
11. Other features may import only that public surface, never another feature's router, service, repository, ORM model or private module.
12. The explicit Alembic model registry may import feature model modules solely to register shared metadata; this is a documented infrastructure exception, not a runtime feature dependency.

For cross-feature operations, call a documented public interface or use a higher-level orchestration service. Do not solve circular imports with lazy imports or arbitrary utility modules.

Use Import Linter as the single static checker for Python module boundaries. Configure forbidden/protected module contracts after the reference feature layout exists and enforce them in CI. Do not add Tach in parallel for the same responsibility.

Do not introduce interfaces, base classes or dependency-injection frameworks without a concrete need.

## 6. Database Architecture

Default database stack:

- PostgreSQL
- SQLAlchemy 2.x async ORM
- asyncpg driver
- Alembic migrations

Conventions:

- Use one shared asynchronous engine and session factory.
- Use a shared declarative Base and centralize model metadata.
- Keep ORM models inside the feature that owns them.
- Repositories use the shared session infrastructure.
- Services control transaction boundaries.
- Use timezone-aware timestamps in UTC.
- Enforce data integrity through database constraints, foreign keys and indexes.
- Review generated Alembic migrations before applying them.
- Never modify an already-applied migration; create a new migration instead.

Cross-feature database relationships must be handled without creating circular module dependencies.

## 7. Authentication and Authorization

Supabase Auth is the default identity provider.

Authentication flow:

1. The frontend authenticates through the Supabase client.
2. Supabase issues an access token.
3. The frontend sends the token in the `Authorization: Bearer` header.
4. FastAPI verifies the token independently.
5. FastAPI resolves the authenticated identity.
6. Application services enforce resource ownership and authorization rules.

Responsibilities:

- `infrastructure/auth/supabase.py`: Supabase token verification adapter.
- `api/v1/deps.py`: `get_current_user` and authentication dependencies.
- `modules/users/`: Application-specific user profiles and user-related business operations.

Security requirements:

- Verify the token signature and relevant claims, including issuer, audience and expiration.
- Use supported verification libraries and Supabase's appropriate signing-key verification mechanism.
- Never trust user IDs supplied by the frontend as proof of identity.
- Treat the validated JWT `sub` as an external identity subject; map it to an application-owned principal or persist it as `auth_subject`/`owner_subject`.
- Do not assume the application's PostgreSQL database is the same Supabase-managed database or can reference `auth.users`.
- Enforce resource ownership and role permissions on the backend.
- Do not implement a separate password or refresh-token system unless explicitly required.

A dedicated `modules/auth/` feature is conditional, not mandatory. Supabase already provides the identity-management functionality.

## 8. Frontend Architecture

Use feature-oriented organization rather than one enormous global components directory.

Recommended structure:

```text
frontend/
└── src/
    ├── app/
    │   ├── router.tsx
    │   └── providers.tsx
    │
    ├── features/
    │   ├── users/
    │   │   ├── api/
    │   │   ├── components/
    │   │   ├── hooks/
    │   │   └── types/
    │   │
    │   └── projects/
    │       ├── api/
    │       ├── components/
    │       ├── hooks/
    │       └── types/
    │
    ├── components/
    │   ├── ui/
    │   └── layout/
    │
    ├── lib/
    │   ├── api/
    │   ├── supabase/
    │   └── utils/
    │
    └── styles/
```

Responsibilities:

- `app/`: Routing and application-level providers.
- `features/`: Feature-specific UI, hooks and API operations.
- `components/ui/`: Shared design-system primitives.
- `components/layout/`: Reusable application shells and layout components.
- `lib/api/`: Typed API client and generated API definitions.
- `lib/supabase/`: Supabase client configuration.
- `lib/utils/`: Small, genuinely shared frontend utilities.

Avoid globally shared components that are actually specific to one feature.

## 9. API Contract and Communication

FastAPI OpenAPI is the source of truth for backend API contracts.

Default approach:

1. Backend defines request and response schemas using Pydantic.
2. FastAPI generates the OpenAPI specification.
3. TypeScript definitions are generated using `openapi-typescript`.
4. Frontend uses a typed fetch client such as `openapi-fetch`.
5. Regenerate API types whenever contracts change.

Do not manually duplicate backend response types throughout the frontend.

API versioning starts at `/api/v1`.

Detailed endpoint, error-envelope and pagination conventions belong in `API.md`.

## 10. Optional Infrastructure

These components are added only when a real requirement justifies them.

| Component | Introduce when |
|---|---|
| Redis | Shared caching, distributed locks or shared rate limiting are required |
| Background worker | Jobs need durable execution, retries or independent processing |
| Celery / ARQ / RQ | A background processing system is justified |
| AI integrations | The product needs AI functionality |
| Email provider | The product needs transactional or notification email |
| Object storage | The product needs persistent file storage |
| WebSockets | Genuine real-time bidirectional communication is required |

Do not install optional infrastructure merely because it appears in an example architecture.

## 11. Background Processing

Short, non-critical operations may use lightweight in-process mechanisms when appropriate.

Use a durable external job queue when work requires persistence, retries, scheduling, independent execution or reliable processing across application restarts.

Background worker entry points and module-specific task definitions are added only when needed.

Do not introduce Celery, Redis or a scheduler by default.

## 12. Deployment Model

The default deployment model is:

- React frontend deployed as a static SPA or supported frontend deployment.
- FastAPI backend deployed as a containerized application.
- PostgreSQL hosted locally through Docker Compose during development or through a managed PostgreSQL provider in production.
- Supabase Auth configured for the appropriate environments.

Production configuration must use environment variables and managed secrets.

Database migrations must execute as a controlled deployment step, not independently in every application replica's startup process.

## 13. Architectural Anti-Patterns

The following are prohibited unless an explicit architectural decision justifies them:

- Microservices for an application that can remain a modular monolith.
- Business logic inside FastAPI routers.
- Direct database queries inside routers.
- SQLAlchemy dependencies inside pure domain logic.
- Cross-feature imports of internal implementation details.
- Circular dependencies.
- Generic repository frameworks without a concrete need.
- Giant `utils.py` or `common.py` dumping grounds.
- Unnecessary interfaces, factories and abstractions.
- Mandatory Redis, Celery or AI integrations for every project.
- Duplicated API contracts between backend and frontend.
- Holding database transactions open during slow external API or LLM calls.

## 14. Architecture Change Policy

Changes to the architecture must be evaluated against:

1. Does the requirement justify the added complexity?
2. Can the requirement be fulfilled using existing modules?
3. Does the change introduce unnecessary dependencies?
4. Does it weaken module boundaries?
5. Does it make testing or deployment harder?
6. Is there a simpler alternative?

Significant changes must be documented in `DECISIONS.md` with:

- Context and problem.
- Options considered.
- Decision.
- Trade-offs and consequences.

The architecture should evolve with demonstrated project needs, not speculative future scale.
