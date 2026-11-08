# API Standards

**Status:** Authoritative default API conventions  
**API framework:** FastAPI  
**API style:** REST  
**Data format:** JSON  
**API specification:** OpenAPI  
**Default API version:** `/api/v1`

> This document defines the default API design and implementation conventions for projects created from this starter. Individual projects define their own endpoints and business contracts based on their PRD. These standards establish how those contracts should be designed, documented, secured and consumed.

## 1. API Design Principles

All APIs must follow these principles:

- Design resource-oriented REST endpoints.
- Use predictable URL structures and HTTP methods.
- Keep business logic out of API routers.
- Validate all incoming data.
- Define explicit request and response schemas.
- Use consistent HTTP status codes.
- Return structured, machine-readable errors.
- Enforce authentication and authorization on the backend.
- Generate frontend API types from the backend's OpenAPI specification.
- Avoid unnecessary endpoints, abstractions and custom protocols.

The API should be understandable without requiring knowledge of its internal implementation.

## 2. API Versioning and URL Conventions

Use URL path versioning.

Default base path:

`/api/v1`

Example endpoints:

```text
GET    /api/v1/users
GET    /api/v1/users/{user_id}
POST   /api/v1/projects
GET    /api/v1/projects/{project_id}
PATCH  /api/v1/projects/{project_id}
DELETE /api/v1/projects/{project_id}
```

### Naming conventions

- Use lowercase paths.
- Use plural nouns for resource collections.
- Use `snake_case` for JSON field names.
- Use stable resource identifiers.
- Use nested paths when the relationship is meaningful and unambiguous.
- Avoid unnecessarily deep URL nesting.
- Do not expose internal database implementation details in URLs.

Prefer:

`/api/v1/projects/{project_id}/members`

Avoid:

`/api/v1/getProjectMembers`

### Versioning rules

1. Begin with `/api/v1`.
2. Make backward-compatible additions within the existing version.
3. Do not change the meaning or type of an existing field incompatibly.
4. Introduce a new API version when a breaking contract change is unavoidable.
5. Document deprecations and migration paths.
6. Do not create a new API version for every minor feature release.

## 3. HTTP Method Conventions

Use HTTP methods according to their intended semantics.

| Method | Purpose | Example |
|---|---|---|
| GET | Retrieve a resource or collection | `GET /projects` |
| POST | Create a resource or initiate an operation | `POST /projects` |
| PUT | Replace a resource representation | `PUT /projects/{id}` |
| PATCH | Partially update a resource | `PATCH /projects/{id}` |
| DELETE | Delete a resource | `DELETE /projects/{id}` |

### Rules

- GET requests must not produce business side effects.
- POST is appropriate for resource creation and operations that do not fit ordinary resource updates.
- PUT represents replacement, not an arbitrary partial update.
- PATCH must define which fields are optional and how null values are interpreted.
- DELETE should not require a request body.
- Do not use GET query parameters to trigger mutations.
- Use action endpoints only when the operation is not naturally represented as ordinary resource CRUD.

Example:

`POST /api/v1/projects/{project_id}/archive`

This can be appropriate when archiving is a meaningful business operation with its own validation and behavior.

Do not create separate endpoints for every trivial property update.

## 4. Request and Response Conventions

### 4.1 Content Types

Default request and response format:

`application/json`

Use appropriate content types for specific operations, such as:

- `multipart/form-data` for file uploads.
- `application/octet-stream` for raw binary transfers.
- `text/event-stream` for Server-Sent Events, when required.
- Other explicitly documented media types for specialized integrations.

Do not accept arbitrary content types without a reason.

### 4.2 Request Validation

Use Pydantic v2 request schemas.

Rules:

- Define explicit request schemas.
- Validate at the API boundary.
- Reject invalid types and malformed payloads.
- Normalize syntactically malformed JSON/body-decoding failures to HTTP 400. Successfully parsed payloads that fail Pydantic schema, type or constraint validation return HTTP 422. FastAPI defaults may require a custom validation handler to preserve this distinction; test both paths.
- Apply reasonable length, range and collection-size constraints.
- Avoid accepting unrestricted dictionaries when the expected structure is known.
- Do not expose SQLAlchemy ORM models directly as request contracts.
- Do not trust user identity or authorization fields supplied in request bodies.

Business rules that depend on database state must also be validated inside the appropriate service and protected by database constraints where applicable.

### 4.3 Response Schemas

Use explicit response schemas for API endpoints.

Rules:

- Define response models for successful operations.
- Expose only fields the caller is authorized to access.
- Do not return passwords, password hashes, tokens, private provider credentials or internal security metadata.
- Avoid returning entire ORM models without a deliberate response schema.
- Keep response contracts stable.
- Do not expose internal exception messages or stack traces.

### 4.4 Response Shape

Do not force every successful response into an unnecessary generic wrapper.

A single-resource response may be:

```json
{
  "id": "c6e1f2b0-8e3a-4c90-9d28-12ac9b1d1234",
  "name": "Project Alpha",
  "created_at": "2026-11-03T12:00:00Z"
}
```

A paginated collection should follow a consistent structure:

```json
{
  "items": [
    {
      "id": "c6e1f2b0-8e3a-4c90-9d28-12ac9b1d1234",
      "name": "Project Alpha"
    }
  ],
  "pagination": {
    "limit": 20,
    "has_more": false,
    "next_cursor": null
  }
}
```

The exact resource fields depend on the feature's response schema.

### 4.5 Data Representation

- Use ISO 8601 timestamps with timezone information.
- Return timestamps in UTC by default.
- Use date-only values for calendar dates that do not represent a point in time.
- Represent identifiers consistently, using UUID strings by default.
- Represent monetary values using integer minor units or decimal strings with an explicit currency.
- Never represent financial values as floating-point numbers.
- Use `null` only when the field is genuinely nullable.
- Document whether omitted fields differ semantically from fields explicitly set to `null`.

## 5. HTTP Status Codes

Use HTTP status codes consistently.

| Code | Meaning | Typical use |
|---|---|---|
| 200 | OK | Successful retrieval or update with a response body |
| 201 | Created | Resource successfully created |
| 202 | Accepted | Operation accepted for asynchronous processing |
| 204 | No Content | Successful operation with no response body |
| 400 | Bad Request | Malformed or syntactically invalid request |
| 401 | Unauthorized | Missing, invalid or expired authentication |
| 403 | Forbidden | Authenticated caller lacks permission |
| 404 | Not Found | Resource does not exist or is intentionally concealed |
| 409 | Conflict | Resource state or uniqueness conflict |
| 413 | Content Too Large | Request or upload exceeds configured limits |
| 415 | Unsupported Media Type | Unsupported request content type |
| 422 | Unprocessable Content | Request validation or semantic input failure |
| 429 | Too Many Requests | Rate limit exceeded |
| 500 | Internal Server Error | Unexpected internal failure |
| 502 | Bad Gateway | Invalid or failed upstream response |
| 503 | Service Unavailable | Required service temporarily unavailable |
| 504 | Gateway Timeout | Upstream operation timed out |

### Rules

- Return `201` for successful creation when a new resource is created.
- Include a `Location` header when it is useful to identify the created resource.
- Return `204` when there is intentionally no response body.
- Return `202` only when processing has been accepted but is not yet complete.
- Do not return `200` for every successful operation.
- Do not use `403` and `401` interchangeably.
- Return `429` with a `Retry-After` header when a meaningful retry time is available.
- Never expose internal exception details through status messages.

## 6. Error Handling

Use **RFC 9457 Problem Details for HTTP APIs** as the standard error representation.

Content type:

`application/problem+json`

Standard fields:

- `type`: URI identifying the problem category.
- `title`: Short human-readable summary.
- `status`: HTTP status code.
- `detail`: Safe explanation of this particular occurrence.
- `instance`: URI identifying the occurrence, when useful.

The application may add extension fields such as `code`, `request_id` and `errors`. *(Implemented in `backend/app/api/schemas.py` and `backend/app/core/exceptions.py`; see [docs/CAPABILITIES.md](CAPABILITIES.md).)*

Keep shared API error schemas, including `ProblemDetails` and validation-error extensions, in `app/api/schemas.py`. Exception handlers control runtime responses but do not automatically document each error in OpenAPI. Declare reusable Problem Details response models and status codes on relevant route/router operations so the generated contract contains these responses.

### Example error response

```json
{
  "type": "https://api.example.com/problems/validation-error",
  "title": "Request validation failed",
  "status": 422,
  "detail": "One or more fields contain invalid values.",
  "instance": "/api/v1/projects",
  "code": "validation_error",
  "request_id": "req_01JXYZ123",
  "errors": [
    {
      "field": "name",
      "code": "string_too_short",
      "message": "Name must contain at least 3 characters."
    }
  ]
}
```

### Error handling rules

1. Use centralized exception handlers.
2. Map known application exceptions to documented HTTP responses.
3. Normalize FastAPI and Pydantic validation errors into the standard error format.
4. Do not expose stack traces, SQL statements, secrets or internal exception messages.
5. Do not return raw provider errors to clients.
6. Preserve a stable machine-readable error `code`.
7. Include a request ID for correlation.
8. Log detailed internal errors on the server, with sensitive information redacted.

### Error code conventions

Use lowercase `snake_case` codes.

Examples:

| Code | Meaning |
|---|---|
| `authentication_required` | A valid authenticated identity is required |
| `invalid_token` | Supplied authentication token is invalid |
| `token_expired` | Authentication token has expired |
| `insufficient_permissions` | Caller lacks required permission |
| `resource_not_found` | Requested resource is unavailable |
| `resource_conflict` | Operation conflicts with current resource state |
| `validation_error` | Request validation failed |
| `rate_limit_exceeded` | Rate limit exceeded |
| `external_service_unavailable` | Required upstream service is unavailable |
| `internal_error` | Unexpected application failure |

The HTTP status and error code must agree. Do not use error codes as substitutes for correct HTTP semantics.

## 7. Authentication and Authorization

Supabase Auth is the default authentication provider.

### 7.1 Authentication Flow

```text
React Frontend
      |
      | Supabase sign-in / sign-up
      v
Supabase Auth
      |
      | Access token (JWT)
      v
Frontend API Client
      |
      | Authorization: Bearer <token>
      v
FastAPI Authentication Dependency
      |
      | Verify signature and claims
      v
Authenticated Application Identity
      |
      v
Authorization / Resource Ownership Checks
```

### 7.2 Request Header

Authenticated requests must send:

```http
Authorization: Bearer <access_token>
```

The frontend obtains and refreshes sessions through the supported Supabase client. It must not independently issue application authentication tokens.

### 7.3 Backend Verification

FastAPI must independently verify incoming access tokens.

For asymmetric Supabase signing keys, use the project's JWKS endpoint and an established JWT verification library.

Verification must include:

- Cryptographic signature validation.
- An explicitly allowed signing algorithm.
- Issuer validation.
- Audience validation.
- Expiration validation.
- Subject validation.
- Any additional claims required by the application's authorization policy.

Support signing-key rotation using the provider's documented key-discovery and cache behavior.

Do not manually implement cryptographic verification.

For legacy symmetric signing configurations, use a supported secure verification strategy. Do not copy the JWT secret into frontend code or expose privileged Supabase keys.

### 7.4 Important JWT Claim Distinction

Do not confuse the Supabase JWT `role` claim with the application's business role.

Supabase's `role` claim is used for the PostgreSQL role and RLS context. It is not automatically the application's `admin`, `manager`, `student` or other business-level role.

Application authorization must use trusted application-specific role and permission data.

Never grant administrative access merely because a token contains a generic authenticated database role.

### 7.5 Authentication Dependencies

The global API dependency layer may provide:

- `get_current_user`: Requires a valid authenticated identity.
- `get_optional_user`: On an endpoint explicitly allowing anonymous access, returns an anonymous/`None` identity only when the Authorization header is absent. If a header is supplied but malformed, unsupported, invalid or expired, return HTTP 401; never silently downgrade an invalid token to anonymous.
- `get_db`: Provides a request-scoped asynchronous database session.

Use authentication dependencies consistently rather than implementing token parsing separately inside every router. A protected endpoint with no token returns HTTP 401. An optional-auth endpoint may proceed anonymously only when no token was supplied.

### 7.6 Authorization

Authentication answers who the caller is. Authorization determines what the caller can do.

Enforce authorization on the backend.

Examples:

- A user can access only their own private projects.
- A user cannot update another user's resources by changing an ID.
- Administrative operations require explicit administrative permissions.
- Organization or team membership must be checked against trusted application data.

For every resource operation, verify ownership or the appropriate permission.

Do not rely on hidden frontend buttons or disabled UI controls for security.

A resource that exists but is intentionally concealed from an unauthorized caller may return `404` rather than disclose its existence.

## 8. Pagination, Filtering and Sorting

Collection endpoints that may return more than a small bounded number of records must support pagination.

### 8.1 Pagination Strategies

Two pagination approaches are supported.

**Offset pagination**

Suitable for small, relatively stable collections:

```http
GET /api/v1/projects?limit=20&offset=0
```

**Cursor pagination**

Preferred for large datasets, frequently changing collections and continuous feeds:

```http
GET /api/v1/projects?limit=20&cursor=<opaque_cursor>
```

Choose the approach based on the feature's actual query patterns. Do not implement both automatically for every endpoint.

### 8.2 Pagination Response Shapes

Keep the outer collection envelope stable, but use metadata that matches the selected strategy. Do not expose cursor-only fields on offset endpoints or imply that an offset endpoint supports cursors.

**Offset response:**

```json
{
  "items": [],
  "pagination": {
    "limit": 20,
    "offset": 40,
    "has_more": true
  }
}
```

**Cursor response:**

```json
{
  "items": [],
  "pagination": {
    "limit": 20,
    "has_more": true,
    "next_cursor": "opaque_cursor_value"
  }
}
```

Rules:

- Use one pagination strategy and one corresponding response schema per endpoint.
- Use a sensible default page size, such as 20.
- Enforce a maximum page size, such as 100, configurable where needed.
- Avoid calculating an exact total count when it is expensive and not required.
- Cursors must be opaque API values, not trusted SQL fragments.
- Cursor pagination must use stable ordering and a deterministic tie-breaker.
- Validate pagination parameters.

### 8.3 Filtering

Use descriptive query parameters:

```http
GET /api/v1/projects?status=active&owner_id=<uuid>
```

Rules:

- Only expose explicitly supported filters.
- Validate filter values.
- Do not translate arbitrary client strings into SQL column names or raw SQL.
- Document filter semantics in OpenAPI.

### 8.4 Sorting

Example:

```http
GET /api/v1/projects?sort=created_at&order=desc
```

Rules:

- Whitelist sortable fields.
- Define a deterministic default sort.
- Define behavior for null values where relevant.
- Add a unique tie-breaker for stable pagination.
- Do not accept arbitrary SQL ordering expressions.

## 9. Idempotency and Duplicate Requests

Idempotency is important for operations where retries could produce duplicate side effects.

It is not necessary to force an idempotency mechanism onto every endpoint.

For operations that require it, use:

```http
Idempotency-Key: <unique-client-generated-key>
```

Examples where it may be necessary:

- Payment initiation.
- Order creation.
- Expensive external operations.
- Resource creation vulnerable to client retries.
- Operations triggered through unreliable networks.

Define:

- Key scope, including the authenticated principal and operation.
- Request payload fingerprinting.
- Behavior when the same key is reused with a different payload.
- How long the idempotency record is retained.
- Concurrency behavior for simultaneous retries.
- Whether the original response is replayed.

Enforce idempotency using persistent storage and suitable database constraints when the operation requires durable guarantees.

Do not claim an endpoint is idempotent merely because it accepts a client-generated identifier.

## 10. Request Tracing and Headers

Every API response should include a server-generated request identifier: *(Implemented in `backend/app/core/middleware.py`; see [docs/CAPABILITIES.md](CAPABILITIES.md).)*

```http
X-Request-ID: req_01JXYZ123
```

Use the request ID consistently in structured backend logs and error responses.

### Standard headers

| Header | Purpose |
|---|---|
| `Authorization` | Bearer token authentication |
| `Content-Type` | Request representation |
| `Accept` | Expected response representation |
| `X-Request-ID` | Request correlation |
| `Idempotency-Key` | Optional idempotent operation key |
| `Retry-After` | Retry guidance after rate limiting |

Expose useful response headers such as `X-Request-ID`, `Retry-After` and `Location` when applicable.

Do not log access tokens, API keys, passwords or sensitive request payloads.

## 11. CORS and Browser Communication

Configure CORS using an explicit list of trusted frontend origins.

Rules:

- Use an explicit trusted-origin allowlist in production. Do not combine wildcard origins with credentialed CORS requests (`allow_credentials=true`). A manually supplied Authorization header is not itself the Fetch credentials mode; explicitly allow the Authorization header in CORS configuration when bearer-token requests need it.
- Configure allowed methods and headers deliberately.
- Allow the `Authorization` and `Content-Type` headers when required.
- Expose required response headers such as `X-Request-ID`.
- Keep local development and production origins configurable.
- Do not treat CORS as authentication or authorization.

Vite's development proxy may forward frontend API requests to FastAPI locally. It does not remove the need for correct production CORS configuration when browsers call the backend directly.

If cookie-based authentication is deliberately introduced, document and implement the corresponding CSRF protections.

## 12. Rate Limiting and Abuse Protection

Rate limiting is conditional based on endpoint risk and operational requirements.

Apply appropriate limits to:

- Authentication-related application endpoints.
- Expensive AI-backed operations.
- Resource-intensive searches.
- File uploads.
- Public endpoints that could be abused.

When a limit is exceeded:

- Return HTTP `429`.
- Return a stable error code.
- Include `Retry-After` when possible.
- Avoid disclosing internal rate-limiter implementation details.

For a single application instance, a simple local limiter may be sufficient for low-risk use cases.

For multiple instances, rate-limit state must be shared or enforced by an appropriate gateway/provider. Do not assume in-memory rate limits work consistently across replicas.

Redis is not a mandatory dependency just for the sake of implementing rate limiting.

## 13. OpenAPI and TypeScript Contract Generation

**The FastAPI application is the source of truth for API contracts.**

FastAPI generates the OpenAPI specification from registered routes, request schemas, response schemas, security declarations and metadata.

The frontend must consume generated API types instead of manually recreating backend request and response interfaces.

### 13.1 Default Tooling

| Responsibility | Tool |
|---|---|
| API implementation | FastAPI |
| API specification | OpenAPI |
| Type generation | `openapi-typescript` |
| Typed HTTP client | `openapi-fetch` |

### 13.2 Generation Workflow

```text
FastAPI Routes + Pydantic Schemas
              |
              v
       OpenAPI Specification
              |
              v
       openapi-typescript
              |
              v
    Generated TypeScript Types
              |
              v
       openapi-fetch Client
              |
              v
         React Frontend
```

### 13.3 Mandatory Rules

1. Define request and response contracts in the backend.
2. Register proper response models and documented status codes.
3. Ensure authentication requirements are represented in OpenAPI.
4. Generate TypeScript definitions from the current OpenAPI specification.
5. Never manually edit generated API type files.
6. Regenerate types whenever an API contract changes.
7. Run TypeScript checks after generation.
8. Validate that generated types are synchronized with the backend specification in CI.

### 13.4 Generation Commands

The implementation must provide a convenient command such as:

```bash
pnpm gen:api
```

This command should:

1. Obtain the OpenAPI specification from the local backend or a deterministic exported schema.
2. Generate TypeScript definitions.
3. Write them to the designated frontend API directory.

The implementation should also provide a CI check that detects stale generated types.

Do not make the frontend independently define interfaces that duplicate backend response schemas.

Frontend-only form validation may still use Zod. Generated API types and runtime form validation solve different problems.

### 13.5 OpenAPI Metadata

Configure meaningful:

- API title.
- API description.
- API version.
- Endpoint tags.
- Request and response schemas.
- Security schemes.
- Error responses.

Keep endpoint documentation useful and accurate.

FastAPI's Swagger UI and ReDoc may be enabled in development. Production exposure must be an explicit deployment decision.

## 14. Health and Operational Endpoints

Use dedicated operational endpoints outside the versioned business API.

Default endpoints:

| Endpoint | Purpose |
|---|---|
| `GET /health` | Liveness check |
| `GET /ready` | Readiness check |

### Liveness

`/health` indicates that the application process is alive.

It should not fail merely because a temporary external dependency is unavailable.

### Readiness

`/ready` verifies whether the application is prepared to serve requests.

It may check critical dependencies such as PostgreSQL.

Operational endpoints must not expose database credentials, environment secrets, internal stack traces or sensitive infrastructure details.

Protect detailed diagnostics if they are needed in production.

## 15. File Uploads and Downloads

File transfer is conditional on product requirements.

For smaller uploads, FastAPI may receive `multipart/form-data`.

For large uploads, prefer a controlled direct-to-object-storage workflow using short-lived signed upload URLs when appropriate.

Rules:

- Enforce upload-size limits.
- Validate the content independently of the client-provided filename and MIME type.
- Generate safe storage object names.
- Restrict permitted formats.
- Do not trust file extensions alone.
- Avoid storing large binary objects directly in ordinary relational tables.
- Define authorization for upload, download and deletion.
- Consider malware scanning when the threat model requires it.
- Ensure signed URLs have appropriate expiry and access scope.

The storage provider and upload architecture belong in `ARCHITECTURE.md` and project-specific decisions when implemented.

## 16. External Webhooks

Webhooks are conditional integrations.

When implementing them:

- Verify provider signatures using the provider's official method.
- Validate timestamps where supported.
- Protect against replay attacks.
- Handle duplicate event delivery.
- Persist or reliably record events before acknowledging them when required.
- Keep handlers idempotent.
- Avoid performing long-running work synchronously inside the webhook request.
- Return appropriate success responses only after the required acknowledgement condition is satisfied.

Never trust an incoming webhook merely because it has a secret-looking payload or a provider event ID.

## 17. Real-Time and Streaming APIs

REST is the default communication pattern.

Use Server-Sent Events when the server needs to stream updates to the client and one-way communication is sufficient.

Use WebSockets only when genuine bidirectional, low-latency communication is required.

Do not introduce WebSockets simply to make an interface appear real-time.

Streaming endpoints must document:

- Authentication behavior.
- Event formats.
- Connection lifecycle.
- Reconnection behavior.
- Error signaling.
- Resource limits and timeouts.

## 18. API Testing and Verification

Every API feature must be tested at the appropriate level.

### Router / Endpoint Tests

Verify:

- Correct status codes.
- Request validation.
- Response schemas.
- Error formats.
- Authentication requirements.
- Authorization behavior.
- Pagination and filtering.
- Correct handling of invalid states.

### Service Tests

Verify business behavior, transaction boundaries and failure handling independently of HTTP details.

### Contract Verification

Ensure:

- OpenAPI matches the implemented API.
- Response schemas are accurate.
- Security requirements are represented.
- Generated TypeScript types are current.
- CI fails when generated types become stale.

### Security Tests

At minimum, verify:

- Missing bearer token.
- Invalid signature.
- Expired token.
- Incorrect issuer or audience.
- Unauthorized resource access.
- Cross-user resource access.
- Permission escalation attempts.
- Invalid input and oversized requests.

The complete testing strategy is defined in `TESTING.md`.

## 19. API Anti-Patterns

The following are prohibited unless explicitly justified:

- Business logic inside routers.
- Direct database queries inside endpoint functions.
- Duplicated frontend and backend API type definitions.
- Returning unfiltered ORM objects.
- Returning `200 OK` for every successful operation.
- Using incorrect HTTP methods or status codes.
- Exposing stack traces or internal exception messages.
- Trusting user IDs supplied by the frontend.
- Treating CORS as an authorization mechanism.
- Treating Supabase's generic JWT database role as an application role.
- Accepting arbitrary sorting or filtering expressions.
- Creating unnecessary API endpoints.
- Forcing all success responses into generic wrappers.
- Implementing custom JWT cryptography.
- Introducing GraphQL, WebSockets or gRPC without a requirement.
- Applying idempotency mechanisms indiscriminately.

## 20. API Change Checklist

Before merging an API-related feature, verify:

- [ ] Endpoint follows the resource naming conventions.
- [ ] HTTP method and status codes are correct.
- [ ] Request validation is implemented.
- [ ] Response schemas are explicit.
- [ ] Authentication and authorization are enforced.
- [ ] Error responses follow the standard problem format.
- [ ] Pagination, filtering and sorting are bounded and validated where applicable.
- [ ] Sensitive information is not exposed.
- [ ] OpenAPI specification is accurate.
- [ ] Generated TypeScript types are updated.
- [ ] Relevant endpoint and security tests pass.
- [ ] Documentation and architectural decisions are updated where necessary.

## 21. Related Documentation

- `PRD.md` — Project-specific product requirements.
- `ARCHITECTURE.md` — System architecture and module boundaries.
- `DATABASE.md` — Database conventions and persistence rules.
- `TESTING.md` — Testing strategy and quality gates.
- `DECISIONS.md` — Significant architectural and API decisions.

## 22. Official References

- [FastAPI — OpenAPI and API Metadata](https://fastapi.tiangolo.com/tutorial/metadata/)
- [FastAPI — Response Models](https://fastapi.tiangolo.com/tutorial/response-model/)
- [Supabase — JSON Web Tokens](https://supabase.com/docs/guides/auth/jwts)
- [Supabase — JWT Signing Keys](https://supabase.com/docs/guides/auth/signing-keys)
- [RFC 9457 — Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457.html)
- [openapi-typescript](https://openapi-ts.dev/introduction)
- [openapi-fetch](https://github.com/openapi-ts/openapi-typescript/blob/main/docs/openapi-fetch/index.md)