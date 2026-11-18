# Testing Standards

**Status:** Authoritative testing and verification standards  
**Frontend test runner:** Vitest  
**Frontend component testing:** React Testing Library  
**Backend test runner:** pytest  
**Backend async testing:** pytest-asyncio  
**HTTP testing:** HTTPX  
**End-to-end testing:** Playwright Test  
**Accessibility testing:** axe-core  
**Purpose:** Define how projects created from this starter verify correctness, prevent regressions, enforce quality and demonstrate that implemented functionality actually works.

> This document defines the default testing strategy. Each project must adapt its test coverage to its PRD, complexity, risk and actual features. The goal is meaningful confidence in application behavior, not a large number of superficial tests.

## 1. Testing Philosophy

Testing is part of implementation, not a separate activity performed only before deployment.

The project must prioritize:

1. Correct business behavior.
2. Data integrity and transaction safety.
3. Authentication and authorization security.
4. Reliable frontend interactions.
5. API contract correctness.
6. End-to-end user workflows.
7. Accessibility and responsive behavior.
8. Prevention of regressions.

### Core principles

- Test observable behavior rather than implementation details.
- Test business rules independently of infrastructure.
- Use real PostgreSQL for database integration tests.
- Mock external systems at their boundaries, not the application's internal logic.
- Keep tests deterministic and independently executable.
- Avoid tests that pass only because another test ran first.
- Do not weaken production code merely to make it easier to test.
- Do not treat code coverage as proof of correctness.
- Fix flaky tests instead of normalizing repeated failures.
- Every meaningful feature must have a corresponding verification strategy.

## 2. Testing Architecture

Use a layered testing strategy.

```text
                  TESTING STRATEGY
                         |
          ┌──────────────┴──────────────┐
          |                             |
       FRONTEND                       BACKEND
          |                             |
     Unit Tests                    Unit Tests
     Component Tests               Service Tests
          |                             |
          └──────────────┬──────────────┘
                         |
                Integration Tests
                         |
                  API / Contract Tests
                         |
                  E2E Browser Tests
                         |
             Accessibility / Visual QA
```

Each testing layer answers different questions.

| Testing layer | What it verifies |
|---|---|
| Unit | Individual functions and isolated business rules |
| Component | UI behavior and user interactions |
| Service | Business orchestration and application rules |
| Integration | Interaction between application components and PostgreSQL |
| API / Contract | HTTP behavior and frontend-backend contract compatibility |
| E2E | Complete user workflows through the real application |
| Accessibility | Common accessibility defects and keyboard usability |
| Visual | Layout, styling and appearance regressions |

Do not write E2E tests for every small function. Use the lowest testing layer that reliably verifies the behavior.

## 3. Frontend Testing

### 3.1 Tooling

| Responsibility | Tool |
|---|---|
| Test runner | Vitest |
| Component testing | React Testing Library |
| User interaction simulation | `@testing-library/user-event` |
| DOM matchers | `@testing-library/jest-dom` |
| Coverage | Vitest coverage with V8 provider |
| Browser testing | Playwright Test |
| Accessibility checks | `@axe-core/playwright` |

Vitest is the default because it integrates with the Vite toolchain.

### 3.2 Unit Tests

Unit tests verify isolated frontend logic.

Examples:

- Date and currency formatting.
- Data transformations.
- Validation helpers.
- Sorting and filtering functions.
- Utility functions.
- State-transition logic.
- Permission calculations that are also enforced by the backend.

Rules:

- Keep pure utility functions independent of React when possible.
- Test normal, boundary and invalid inputs.
- Include regression tests for previously discovered defects.
- Do not test trivial language or framework behavior.

### 3.3 Component Tests

Use React Testing Library to verify components from a user's perspective.

Examples:

- Form validation.
- Button interactions.
- Modal opening and closing.
- Navigation behavior.
- Loading indicators.
- Error messages.
- Empty states.
- Data-table filtering.
- Conditional rendering based on user permissions.

Use `user-event` for realistic user interactions wherever practical.

Prefer accessible queries such as:

- `getByRole`
- `getByLabelText`
- `getByPlaceholderText`
- `getByText`

Avoid relying excessively on implementation-specific CSS selectors, component internals or generated class names.

### Component testing rules

1. Test what users can observe and interact with.
2. Test keyboard interaction where relevant.
3. Test disabled and invalid states.
4. Test asynchronous loading and error behavior.
5. Avoid asserting implementation details such as internal state variable names.
6. Mock external API boundaries when the component test does not need a real backend.
7. Do not mock the component itself or the behavior being tested.

### 3.4 React Hooks and State

Test custom hooks when they contain meaningful reusable behavior.

Examples:

- Authentication state.
- Query-state transformations.
- Complex form logic.
- Reusable pagination logic.
- Nontrivial client-side state management.

Do not create tests for trivial wrapper hooks that merely expose an existing library function without adding behavior.

### 3.5 Frontend API Testing

Frontend API tests should verify:

- Correct API method and endpoint usage.
- Request payload construction.
- Loading and success behavior.
- Error handling.
- Authentication header handling.
- Empty and invalid responses where relevant.

Use mocked network responses for isolated component and frontend unit tests.

Do not use frontend API mocks as a substitute for backend API integration testing.

## 4. Backend Testing

### 4.1 Tooling

| Responsibility | Tool |
|---|---|
| Test framework | pytest |
| Async tests | pytest-asyncio |
| HTTP client | HTTPX |
| Coverage | pytest-cov |
| Python lint and formatting | Ruff |
| Python static type checking | Pyright |

### 4.2 Unit Tests

Prioritize unit tests for pure domain logic.

Examples:

- Pricing and discount calculations.
- Permission and access rules.
- State transitions.
- Recommendation calculations.
- Validation functions.
- Business-specific algorithms.
- Data transformations.

Rules:

- Avoid database connections in pure unit tests.
- Avoid starting the FastAPI application.
- Use deterministic inputs.
- Test boundary values and failure conditions.
- Use parameterized tests when several inputs share the same expected behavior.

Pure domain logic should be easy to test without infrastructure.

### 4.3 Service Tests

Test business orchestration independently from HTTP handling.

Verify:

- The correct business operations are performed.
- Validation occurs before state changes.
- Permissions are checked.
- Database changes follow the expected transaction boundary.
- Failures do not leave inconsistent state.
- External integrations are invoked appropriately.
- Retryable and non-retryable failures are handled correctly.

Use test doubles at genuine boundaries when a real infrastructure integration is unnecessary.

Do not mock every repository call in every service test. A test that only verifies a chain of mocked method calls provides limited confidence in business behavior.

### 4.4 Repository Tests

Repository tests must verify real persistence behavior against PostgreSQL.

Examples:

- Create and retrieve operations.
- Filtering and sorting.
- Pagination.
- Joins and relationship loading.
- Constraint behavior.
- Unique-conflict handling.
- Cascading and restricted deletion.
- Transaction rollback.
- Query behavior for null values.
- Concurrent access where relevant.

**SQLite must not be used as the sole database integration-test environment for a PostgreSQL application.**

SQLite does not reproduce all PostgreSQL types, locking behavior, constraints or SQL semantics.

Use PostgreSQL for integration testing.

### 4.5 API / Endpoint Tests

Use FastAPI's test facilities with pytest and HTTPX.

Verify:

- HTTP method and route behavior.
- Request validation.
- Correct response schemas.
- Status codes.
- Error response format.
- Authentication and authorization.
- Pagination and filtering.
- Resource ownership.
- Rate limiting where applicable.
- Invalid and unexpected states.

Endpoint tests should verify the application from the HTTP boundary rather than directly invoking router implementation details.

Use `TestClient` for straightforward synchronous-style tests.

Use `httpx.AsyncClient` with `ASGITransport` and appropriate lifespan management when asynchronous test behavior or direct async interaction is required.

Do not unnecessarily mix synchronous and asynchronous test strategies.

## 5. PostgreSQL Integration Testing

Database integration tests must use an isolated test PostgreSQL database.

### Requirements

- Use the same PostgreSQL major version as the project's intended runtime.
- Never point integration tests at the production database.
- Use a dedicated test database or isolated test environment.
- Apply Alembic migrations before testing.
- Use deterministic test data.
- Isolate tests from one another.
- Clean up data after execution.
- Verify database constraints using actual database operations.

### Test environment

The default local approach is a dedicated PostgreSQL service managed through Docker Compose or a dedicated test container.

CI should provide its own isolated PostgreSQL service.

### Isolation strategy

Choose an appropriate isolation strategy for the test suite:

- Transaction rollback for tests whose changes can safely remain inside an outer transaction.
- Per-test database cleanup where transaction isolation is insufficient.
- Separate databases or schemas for parallel test workers when parallel execution is required.

Do not assume a transaction rollback can isolate every test when code commits internally or uses independent database connections.

Test fixtures must not leak mutable state between tests.

### Migration testing

Every meaningful migration change should be verified against PostgreSQL.

At minimum:

1. Initialize an empty test database.
2. Run `alembic upgrade head`.
3. Verify the expected schema exists.
4. Execute relevant integration tests.
5. Verify migration compatibility where existing data or deployed schema matters.

A migration that only works on an already initialized developer database is not sufficiently verified.

## 6. Authentication and Authorization Testing

Authentication and authorization are security-critical.

They require dedicated test coverage.

### Authentication test cases

Verify:

- Missing access token.
- Invalid token.
- Invalid signature.
- Expired token.
- Incorrect issuer.
- Incorrect audience.
- Missing required claims.
- Unsupported signing algorithm.
- Unknown or invalid signing key.
- Signing-key rotation behavior where applicable.

Use a generated test signing key and a controlled JWKS fixture/server or mocked JWKS transport for deterministic tests of the actual verification logic. Standard local tests and pull-request CI must not require a live Supabase project, network access to Supabase or production credentials.

Do not depend on a developer's real Supabase session or production credentials. A dependency override may isolate downstream business behavior, but it does not replace tests of the JWT verifier itself.

A dependency override may be appropriate when isolating downstream business behavior, but it must not replace testing the JWT verification adapter itself.

### Authorization test cases

Verify:

- A user can access their own permitted resources.
- A user cannot access another user's private resources.
- Users cannot escalate permissions by modifying request payloads.
- Administrative routes require appropriate permissions.
- Deleted or inaccessible resources are handled correctly.
- Tenant or organization boundaries are enforced where applicable.

For every user-owned resource, test cross-user access explicitly.

**A passing login test does not prove that the application's authorization is secure.**

## 7. End-to-End Testing

### 7.1 Tooling

Use Playwright Test for automated browser testing.

Official documentation: https://playwright.dev/

Playwright tests must verify complete user journeys through the actual rendered application.

### 7.2 What to Test

Examples:

**Authentication**

- Sign up.
- Sign in.
- Protected route access.
- Sign out.
- Expired or invalid session behavior.

**Core application workflows**

- Create a resource.
- View the resource.
- Update it.
- Delete it.
- Verify that unauthorized users cannot access it.

**Forms**

- Successful submission.
- Missing required fields.
- Invalid data.
- Server-side validation errors.
- Network failures.
- Duplicate submissions where relevant.

**Navigation**

- Route transitions.
- Browser refresh.
- Deep links.
- Protected route redirects.
- Unknown routes.

### 7.3 E2E Test Principles

- Test the application as a real user interacts with it.
- Use accessible locators.
- Isolate tests from each other.
- Avoid relying on test execution order.
- Use controlled test accounts and deterministic data.
- Avoid arbitrary fixed sleeps.
- Prefer Playwright's auto-waiting and web-first assertions.
- Avoid selecting elements by unstable generated class names.
- Clean up created data or use dedicated test environments.
- Verify meaningful outcomes rather than merely checking that a button was clicked.

Do not use browser tests as a replacement for unit and integration tests.

### 7.4 Authentication in E2E Tests

Never use production accounts or production authentication credentials in automated tests.

Use an explicitly test-only authentication setup that preserves backend token verification and authorization behavior. The default PR pipeline should use test signing material and a controlled JWKS fixture/server; it must not require live Supabase credentials. Use a dedicated local or hosted Supabase test project only for optional provider-integration smoke tests or a separate project-backed E2E workflow.

Do not bypass backend authorization in E2E tests simply to make the workflow easier. Any test-only auth path must be enabled only in a test environment and fail closed elsewhere. Keep credentials in CI secrets only when a dedicated external test project is deliberately used. Frontend component tests may mock the Supabase client when provider integration itself is not under test.

## 8. Accessibility Testing

Accessibility must be tested as part of regular frontend development.

### Tooling

Use:

- `@axe-core/playwright` for browser-based automated accessibility checks.
- React Testing Library for accessible component behavior.
- Manual keyboard and focus verification.

### Automated checks

Test important screens and workflows for common violations, including:

- Missing accessible names.
- Invalid ARIA attributes.
- Contrast violations detectable by the tool.
- Duplicate IDs.
- Improper relationships between form controls and labels.
- Common semantic HTML issues.

### Manual checks

Automated accessibility tools cannot identify every accessibility defect.

Verify manually where relevant:

- Keyboard navigation.
- Visible focus.
- Logical tab order.
- Dialog focus management.
- Escape-key behavior.
- Screen-reader labels and announcements.
- Reduced-motion behavior.
- Zoom and reflow usability.

Use WCAG 2.2 AA as the default accessibility target.

Do not treat a clean axe report as proof of complete accessibility compliance.

## 9. Visual Regression and UI Verification

Visual quality is not established by successful builds or functional tests alone.

Use two complementary approaches.

### 9.1 Browser-Based Visual Inspection

For meaningful UI changes:

1. Start the application.
2. Navigate to the affected page.
3. Inspect the actual rendered interface.
4. Verify desktop and mobile layouts.
5. Test interactive states.
6. Inspect alignment, typography, spacing and overflow.
7. Check loading, empty and error states.
8. Review the interface using Impeccable.

Use Playwright browser automation or the available browser-inspection tools.

### 9.2 Screenshot Regression Testing

Use Playwright screenshot comparisons selectively for stable, important pages and components.

Examples:

- Shared application shell.
- Navigation.
- Important dashboards.
- Critical forms.
- Reusable design-system components.

Rules:

- Keep browser versions, fonts, test data and viewport sizes consistent.
- Use deterministic content.
- Avoid unnecessary animation during screenshot capture.
- Review screenshot differences instead of blindly accepting new baselines.
- Update baselines only when the visual change is intentional and approved.

Do not introduce screenshot assertions for every component by default. Excessive screenshot snapshots create maintenance overhead and noisy failures.

### 9.3 Impeccable

Use Impeccable as the design-quality verification tool in accordance with `DESIGN.md`.

Run appropriate critique, audit and detector checks after meaningful UI changes.

Do not treat Impeccable as a replacement for Playwright functionality tests, accessibility checks or human visual judgment.

## 10. Test Organization

### 10.1 Backend Structure

```text
backend/
└── tests/
    ├── conftest.py
    │
    ├── unit/
    │   ├── domain/
    │   └── services/
    │
    ├── integration/
    │   ├── repositories/
    │   ├── api/
    │   └── database/
    │
    └── security/
        ├── authentication/
        └── authorization/
```

This is a target organization, not a requirement to create empty directories.

As the project grows, tests may be organized by feature when that makes ownership clearer.

### 10.2 Frontend Structure

```text
frontend/
├── src/
│   ├── features/
│   │   └── projects/
│   │       ├── components/
│   │       └── __tests__/
│   │
│   └── components/
│       └── ui/
│
├── e2e/
├── playwright.config.ts
└── vitest.config.ts
```

Keep tests close to the features or components they verify where appropriate.

Keep E2E tests in a separate location because they test complete user journeys rather than individual component implementations.

## 11. Fixtures, Mocks and Test Data

### 11.1 Fixtures

Use pytest fixtures for reusable backend test setup.

Examples:

- Test application.
- Async HTTP client.
- Test database session.
- Authenticated test user.
- Test JWT signing keys.
- Seeded test records.
- External-service test doubles.

Use fixture scope deliberately.

A shared fixture must not introduce hidden state dependencies between tests.

### 11.2 Frontend Test Data

Use reusable factories and fixtures where they simplify test setup.

Avoid duplicating large hardcoded objects throughout the test suite.

Keep test data deterministic and representative of actual API contracts.

### 11.3 Mocking Strategy

Mock external boundaries when a test does not need to verify the real integration.

Appropriate examples:

- Email providers.
- AI APIs.
- Payment providers.
- External storage.
- Third-party webhook services.

Do not mock PostgreSQL in database integration tests.

Do not mock internal business logic merely to make tests pass.

For external HTTP calls, use a controlled HTTP mock or provider-specific test adapter.

Mocks must reflect actual provider contracts closely enough to catch meaningful integration mistakes.

### 11.4 Deterministic Testing

Tests should not depend on:

- Current real-world time.
- Random values without controlled seeds.
- External network availability.
- Unstable public APIs.
- Developer-specific environment variables.
- Previously executed tests.

Control clocks, randomness and external responses when they affect test results.

## 12. Coverage Standards

Coverage is a diagnostic measure, not a substitute for meaningful assertions.

The project must track coverage for important application logic and identify untested critical paths.

### Priorities

Give special attention to:

- Domain and business rules.
- Authorization and ownership checks.
- Database transaction behavior.
- Validation and error handling.
- Financial or irreversible operations.
- State transitions.
- External integration failure paths.

### Coverage policy

- Generate coverage reports for frontend and backend tests.
- Review coverage for changed code when evaluating meaningful changes.
- Prioritize branch coverage for important business logic.
- Do not write meaningless tests merely to increase percentages.
- Do not exclude difficult code from coverage reports simply to make numbers look better.

Do not impose an arbitrary global percentage on the initial empty starter repository.

After the first reference implementation, establish reasonable coverage thresholds for critical modules and enforce them in CI. Adjust thresholds based on real code and risk rather than using one percentage for every part of the application.

## 13. Static Analysis and Code Quality

Testing is only one part of verification.

### Frontend quality checks

| Check | Tool |
|---|---|
| Type safety | TypeScript strict mode |
| Linting | ESLint |
| Unit tests | Vitest |
| Component tests | React Testing Library |
| Formatting | Prettier |
| Production build | Vite |

### Backend quality checks

| Check | Tool |
|---|---|
| Linting | Ruff |
| Formatting | Ruff formatter |
| Type checking | Pyright (strict for application code) |
| Import boundary checks | Import Linter |
| Unit tests | pytest |
| Async tests | pytest-asyncio |
| HTTP tests | HTTPX |
| Coverage | pytest-cov |

Rules:

- Quality checks must run consistently in development and CI.
- Type errors must not be ignored without an explicit reason.
- Avoid broad `Any` usage in TypeScript and Python.
- Do not silence linting rules globally to make CI green.
- Do not use blanket type-ignore directives.
- Generated files must follow their designated generation workflow.

## 14. CI Testing and Quality Gates

GitHub Actions is the default CI environment.

All required checks must run on pull requests and relevant pushes to the primary branch.

### 14.1 Frontend CI

The frontend job should run:

1. Install dependencies using the committed lockfile.
2. Run ESLint.
3. Run TypeScript checks.
4. Run Vitest unit and component tests.
5. Generate coverage reports where configured.
6. Build the production frontend.

### 14.2 Backend CI

The backend job should run:

1. Set up the configured Python version.
2. Install dependencies using `uv.lock`.
3. Run Ruff linting.
4. Check formatting.
5. Run Pyright with strict checking for application code.
6. Run Import Linter module-boundary contracts.
7. Start an isolated PostgreSQL service.
8. Apply Alembic migrations to a fresh database.
9. Run pytest unit tests.
10. Run database integration and API tests.
11. Generate coverage reports.

### 14.3 Contract CI

When the backend API contract changes:

1. Generate the OpenAPI specification.
2. Regenerate TypeScript API types.
3. Verify the generated files are synchronized.
4. Run TypeScript checks.

A stale generated API client must fail CI.

### 14.4 E2E CI

Run Playwright E2E tests against a controlled application environment.

For the reference application, require E2E checks in pull-request validation.

For larger future applications, select appropriate smoke and critical-journey tests for pull requests and run broader suites on scheduled or pre-release workflows where necessary.

### 14.5 Merge Requirements

A pull request must not be considered ready merely because the application compiles.

Required checks must pass:

- Frontend lint.
- Frontend type checking.
- Frontend unit and component tests.
- Frontend production build.
- Backend lint and formatting.
- Backend type checking.
- Backend unit tests.
- Relevant PostgreSQL integration tests.
- Migration verification.
- API contract synchronization.
- Relevant E2E tests.
- Applicable accessibility checks.

Run secret and dependency scans in CI and the repository's maintenance workflow. The baseline should include gitleaks for secret detection, pip-audit for Python dependencies and pnpm audit for frontend dependencies. Triage advisories deliberately: document accepted risk and remediation plans rather than silently suppressing scanner findings. Configure Dependabot or an equivalent dependency-update workflow where appropriate.

### 14.1 Triaged Dependency Advisories

| Advisory ID | Package | Scope | Severity | Status | Rationale & Remediation Plan |
|---|---|---|---|---|---|
| `GHSA-fc5q-39xc-vjpf` | `picomatch` `<=4.0.7` | Dev/build-time only (`@tailwindcss/vite` -> `vite` -> `picomatch`) | High | Triaged / Accepted Risk | ReDoS vulnerability in single-branch repeated extglobs. Sub-dependency of build-time tools (Vite/fdir); not bundled or exposed in runtime production client artifacts. Upstream has no patched version yet (`<0.0.0`). Triaged via `pnpm.auditConfig.ignoreGhsas` in `frontend/package.json`. Will remove ignore once Vite/picomatch releases a patched version. |

A failure must be investigated, not hidden by disabling the check.

## 15. Running Tests Locally

Provide convenient, documented commands in the frontend package scripts, backend `pyproject.toml` and project `Makefile`.

Suggested command conventions:

### Frontend

```bash
# Run tests in watch mode
pnpm test

# Run tests once
pnpm test:run

# Run coverage
pnpm test:coverage

# Run linting
pnpm lint

# Run TypeScript checks
pnpm typecheck

# Run production build
pnpm build

# Run browser tests
pnpm test:e2e
```

### Backend

```bash
# Run all backend tests
uv run pytest

# Run only unit tests
uv run pytest tests/unit

# Run integration tests
uv run pytest tests/integration

# Run security tests
uv run pytest tests/security

# Generate coverage
uv run pytest --cov=app --cov-report=term-missing

# Ruff checks
uv run ruff check .

# Verify formatting
uv run ruff format --check .

# Python type checking
uv run pyright
```

These are naming conventions for the commands to implement. The actual scripts and paths must match the repository's configuration.

## 16. Test Reliability and Debugging

Flaky tests reduce confidence in the entire suite.

### Rules

- Never rely on arbitrary fixed sleeps.
- Use deterministic fixtures.
- Avoid unnecessary shared mutable state.
- Avoid order-dependent tests.
- Do not swallow assertion failures.
- Do not automatically skip failing tests to keep CI green.
- Do not increase timeouts without investigating the underlying delay.
- Do not repeatedly retry a failing test as a substitute for fixing it.

When a test fails:

1. Reproduce the failure.
2. Inspect the assertion and failure output.
3. Inspect logs and relevant traces.
4. Identify whether the defect is in application code, test setup or environment.
5. Fix the root cause.
6. Re-run the affected test.
7. Run the relevant broader suite.
8. Add a regression test when appropriate.

### Playwright Debugging

Use Playwright's HTML report and Trace Viewer to investigate browser-test failures.

Configure CI to retain traces on test retries or failures as appropriate.

A retry is a debugging aid, not evidence that a flaky test is acceptable.

Do not blindly accept a retry-passing result without understanding why the first run failed.

## 17. Agent Testing Responsibilities

Coding agents must treat tests as part of completing a feature.

Before implementation:

1. Read the relevant product requirements.
2. Inspect existing tests and testing conventions.
3. Identify the behavior that needs verification.
4. Determine the appropriate testing layers.
5. Identify security, data integrity and regression risks.

During implementation:

1. Write tests for important business rules.
2. Add tests for validation and failure cases.
3. Use real PostgreSQL integration tests when persistence behavior is involved.
4. Add component tests for meaningful UI behavior.
5. Add or update E2E tests for important user journeys.

After implementation:

1. Run relevant tests.
2. Run applicable lint and type checks.
3. Run the relevant production build.
4. Verify browser behavior for meaningful UI changes.
5. Run accessibility and design checks when applicable.
6. Inspect failures and resolve them.
7. Report exactly which checks were run and which were not.

### Reporting requirements

The agent must distinguish between:

- Checks that passed.
- Checks that failed.
- Checks that were not run.
- Checks blocked by missing environment configuration.
- Behavior that remains unverified.

Never claim that the full test suite passed when only selected tests were executed.

Never claim that browser verification or accessibility checks were completed without actually performing them.

## 18. Definition of Done

A feature is not complete until its applicable verification requirements are satisfied.

- [ ] Requirements and acceptance criteria are met.
- [ ] Relevant unit tests exist and pass.
- [ ] Component tests cover meaningful UI behavior.
- [ ] Service and integration tests cover important business behavior.
- [ ] PostgreSQL behavior is tested when persistence is involved.
- [ ] Authentication and authorization are tested for protected resources.
- [ ] API response and error contracts are verified.
- [ ] Generated API types are synchronized.
- [ ] Relevant E2E workflows pass.
- [ ] Accessibility checks are performed where applicable.
- [ ] Visual browser verification is complete for meaningful UI changes.
- [ ] Lint and type checks pass.
- [ ] Relevant production builds pass.
- [ ] Documentation is updated when required.
- [ ] Unresolved failures and limitations are disclosed.

The required checks depend on the changed functionality. A backend-only change does not automatically require a full screenshot regression suite, but it must not bypass relevant backend, contract or security tests.

## 19. Related Documentation

- `PRD.md` — Project-specific requirements and acceptance criteria.
- `ARCHITECTURE.md` — Module boundaries and system architecture.
- `API.md` — API contracts and authentication requirements.
- `DATABASE.md` — Database and transaction conventions.
- `DESIGN.md` — Visual quality and frontend verification standards.
- `DECISIONS.md` — Significant testing and engineering decisions.

## 20. Official References

### Frontend testing
- [Vitest](https://vitest.dev/guide/)
- [Vitest Coverage](https://vitest.dev/guide/coverage)
- [React Testing Library](https://testing-library.com/docs/react-testing-library/intro/)
- [Testing Library user-event](https://testing-library.com/docs/user-event/intro/)

### Backend testing
- [pytest](https://docs.pytest.org/en/stable/)
- [pytest Fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)
- [pytest-asyncio](https://pytest-asyncio.readthedocs.io/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [HTTPX](https://www.python-httpx.org/)

### Browser and accessibility testing
- [Playwright Best Practices](https://playwright.dev/docs/best-practices)
- [Playwright Trace Viewer](https://playwright.dev/docs/trace-viewer)
- [Playwright Accessibility Testing](https://playwright.dev/docs/accessibility-testing)
- [axe-core](https://github.com/dequelabs/axe-core)

### Code quality
- [Ruff](https://docs.astral.sh/ruff/)
- [Pyright](https://github.com/microsoft/pyright)
- [TypeScript](https://www.typescriptlang.org/docs/)
- [ESLint](https://eslint.org/docs/latest/)