---
trigger: model_decision
description: "Load for FastAPI routes, request/response schemas, services, API contracts, Supabase JWT verification, authorization, OpenAPI generation, or backend module boundaries."
---

# Backend and API Rules

Follow docs/ARCHITECTURE.md and docs/API.md. The default is a feature-first modular monolith, not microservices.

- Routers translate HTTP input/output and delegate use cases to services.
- Services orchestrate business operations and own transaction boundaries.
- Repositories own persistence queries and do not independently commit.
- Domain logic remains independent of FastAPI, SQLAlchemy and external I/O.
- main.py is the composition root; keep it focused on application construction and lifecycle.
- Shared infrastructure must not import feature modules.

A feature's public cross-module surface is its public.py module (or a deliberately documented package __init__.py). Other features may import only that public surface, never another feature's router, service, repository, model or private implementation. Cross-feature workflows should be orchestrated by a higher-level service or explicit public interface, not by circular imports.

Use Import Linter as the single static checker for Python module boundaries. Configure and enforce contracts after the reference feature/package layout exists. Do not add both Import Linter and Tach for the same responsibility.

## HTTP and contracts

- Use versioned REST endpoints under /api/v1.
- Define explicit Pydantic v2 request and response schemas.
- Use correct HTTP methods and status codes; document error responses in OpenAPI.
- Standardize errors as RFC 9457 Problem Details with application/problem+json.
- Keep shared API schemas such as ProblemDetails in app/api/schemas.py.
- Declare Problem Details response models/status codes in route or router OpenAPI responses. An exception handler alone does not document these responses.
- A malformed JSON body must be normalized to HTTP 400; a successfully parsed body that fails Pydantic/schema validation is HTTP 422. Add tests for both paths.
- Do not expose ORM models, stack traces, SQL, provider errors or internal exception details as public contracts.
- FastAPI OpenAPI is the source of truth for frontend API types. Generate TypeScript definitions; do not hand-edit generated output.

Use one pagination contract per endpoint. Offset responses expose offset metadata; cursor responses expose next_cursor. Do not return cursor-only fields for offset pagination.

## Authentication and authorization

Supabase Auth is the default identity provider. The browser obtains tokens from the Supabase client; FastAPI independently verifies signature, allowed algorithm, issuer, audience, expiry and subject using a supported JWT library and provider key-discovery mechanism.

- Missing Authorization header may resolve to an anonymous identity only on an explicitly public/optional-auth endpoint.
- If an Authorization header is supplied but malformed, unsupported, invalid or expired, return 401. Never silently downgrade an invalid token to anonymous.
- A protected endpoint with no token returns 401.
- Authentication establishes identity; application authorization checks roles, permissions, tenant membership and resource ownership.
- The Supabase JWT role claim is not an application business role.
- Never use client-supplied owner IDs as proof of ownership.
- Do not assume the application database shares Supabase's managed Postgres instance or can reference auth.users. Map the validated JWT sub to an application-owned principal or store it as an external auth_subject, as specified in docs/DATABASE.md.

For each user-owned resource, test that user A cannot read, mutate or delete user B's resource.

## Error handling and CORS

Normalize known application errors centrally. Return safe, stable machine-readable codes and a request ID. Keep detailed, redacted diagnostics server-side.

Use an explicit trusted-origin allowlist in production. If credentialed CORS is enabled, do not combine it with wildcard origins. Explicitly allow Authorization and Content-Type headers when needed and expose only required response headers. CORS is not authorization.

## OpenAPI and local generation

The application factory and OpenAPI export must be importable without starting Uvicorn, connecting to PostgreSQL or contacting external services. Generate the specification from the app factory with deterministic output paths based on the repository/script location, not the caller's current working directory. Do not put database connection side effects at module import time.

Use the actual project scripts and commands documented in README.md; do not invent commands.
