---
trigger: model_decision
description: "Load when writing or reviewing tests, CI workflows, static analysis, accessibility checks, browser verification, dependency scanning or release quality gates."
---

# Testing and Quality Rules

Follow docs/TESTING.md. Choose verification proportional to behavior and risk; never equate a build with correctness.

## Required testing approach

- Backend pure business rules: pytest unit tests.
- Backend APIs: HTTPX/FastAPI tests for status, schemas, errors, authentication and authorization.
- Persistence behavior: integration tests against real PostgreSQL, not SQLite-only substitutes.
- Frontend components: Vitest and React Testing Library.
- Critical user journeys: Playwright.
- Common accessibility regressions: axe-core plus keyboard/manual checks.
- Static checks: Ruff, Pyright strict, ESLint and TypeScript strict checks.
- Keep test data deterministic; control time and randomness and mock external services at their boundary.

Every user-owned resource needs a cross-user authorization test. Test invalid/expired JWT behavior as well as the valid-token path.

## Deterministic Supabase testing without live credentials

Ordinary local tests and standard pull-request CI must not require a live Supabase project or production credentials.

- Test the actual backend JWT verification adapter using a generated test signing key and a controlled JWKS fixture/server or mocked JWKS transport. Exercise signature and claim validation; do not replace all verifier tests with a dependency override.
- Use a frontend Supabase client mock for component/integration tests that only need to exercise UI state.
- For end-to-end tests, use an explicitly test-only auth configuration with test signing material, or a dedicated local/test Supabase project when the real provider integration itself is under test.
- A separate optional smoke/E2E workflow may use a dedicated Supabase test project and CI secrets. Never use production identities or credentials.
- Any test-only auth bypass or signing configuration must fail closed outside the test environment and must never ship as a production path.

## CI

Use GitHub Actions. Install dependencies from committed lockfiles. Run lint, formatting, strict type checks, unit/integration tests, migration checks against fresh PostgreSQL, OpenAPI/type-generation drift checks and production builds. Add secret and dependency scanning (for example gitleaks, pip-audit and pnpm audit) with deliberate triage of false positives and advisories. Configure Dependabot where useful.

Do not impose a global coverage percentage on the empty starter. After a real reference feature exists, set thresholds based on critical paths and actual risk.
