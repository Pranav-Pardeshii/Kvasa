# Database Standards

**Status:** Authoritative default database conventions
**Default database:** PostgreSQL
**ORM:** SQLAlchemy 2.x (async)
**Driver:** asyncpg
**Migrations:** Alembic

> This document defines the default database engineering standards for projects created from this starter. Individual projects must define their own database schema based on their PRD. These conventions establish how that schema is implemented and maintained.

## 1. Database Architecture

Use PostgreSQL as the default relational database.

The default database stack:

| Responsibility       | Technology                                   |
| -------------------- | -------------------------------------------- |
| Database             | PostgreSQL                                   |
| ORM                  | SQLAlchemy 2.x                               |
| Database driver      | asyncpg                                      |
| Database access      | SQLAlchemy AsyncSession                      |
| Migrations           | Alembic                                      |
| Configuration        | pydantic-settings                            |
| Development database | Docker Compose                               |
| Production database  | Managed PostgreSQL or self-hosted PostgreSQL |

### Principles

- Use a single PostgreSQL database by default.
- Use asynchronous database access throughout the FastAPI application.
- Keep database access behind feature-owned repositories.
- Keep business rules out of ORM models and repository methods.
- Enforce data integrity at the database level, not only through application validation.
- Treat database migrations as version-controlled application code.
- Avoid premature database partitioning, sharding, replication and other advanced infrastructure.

A project may use another database only when its requirements justify the change and the decision is recorded in `DECISIONS.md`.

## 2. Database Directory Organization

Database infrastructure is shared, but database models belong to the features that own them.

```text
backend/
├── app/
│   ├── infrastructure/
│   │   └── database/
│   │       ├── base.py
│   │       ├── session.py
│   │       └── model_registry.py
│   │
│   └── modules/
│       ├── users/
│       │   ├── models.py
│       │   └── repository.py
│       │
│       └── projects/
│           ├── models.py
│           └── repository.py
│
├── migrations/
│   ├── env.py
│   └── versions/
│
└── alembic.ini
```

### Responsibilities

| File                   | Responsibility                                                |
| ---------------------- | ------------------------------------------------------------- |
| `base.py`              | Shared SQLAlchemy declarative base and metadata conventions   |
| `session.py`           | Async engine, connection pool and session factory             |
| `model_registry.py`    | Imports feature models so Alembic can discover their metadata |
| `models.py`            | Feature-owned SQLAlchemy models                               |
| `repository.py`        | Feature-owned queries and persistence operations              |
| `migrations/env.py`    | Alembic migration configuration and metadata registration     |
| `migrations/versions/` | Version-controlled migration revisions                        |

A single shared declarative metadata registry must be used across the application.

Alembic must import every model module before evaluating `target_metadata`. Otherwise, autogeneration may incorrectly conclude that existing tables are missing or fail to detect new models.

Do not create a separate declarative Base for every feature.

If a feature grows significantly, its `models.py` and `repository.py` may become packages containing multiple files.

## 3. SQLAlchemy Conventions

### 3.1 ORM Style

Use SQLAlchemy 2.x typed declarative mappings.

Preferred conventions:

- Use `DeclarativeBase`.
- Use `Mapped[...]` and `mapped_column()`.
- Use explicit SQLAlchemy types.
- Use explicit foreign-key definitions.
- Define relationships deliberately.
- Use `select()`, `insert()`, `update()` and `delete()` statements.
- Use `await session.execute()` and the appropriate async result methods.

Avoid legacy SQLAlchemy query patterns such as `session.query()` in new code.

Keep ORM models focused on persistence mapping, relationships and database-level constraints. Complex business logic belongs in the feature's service or domain layer.

### 3.2 Table and Column Naming

Use lowercase `snake_case` for table and column names.

Prefer consistent naming across the database:

- `users`
- `projects`
- `created_at`
- `updated_at`
- `user_id`
- `project_id`

Use explicit table names instead of relying on unpredictable naming conventions.

Use meaningful names for foreign keys, indexes and constraints. Configure a consistent SQLAlchemy metadata naming convention so automatically generated database objects remain predictable.

### 3.3 Primary Keys

Use UUID primary keys as the default for application entities, especially user-owned resources and records exposed through APIs.

Use PostgreSQL UUID support and generate UUIDs using a consistent application or database strategy.

Integer identity keys (`BIGINT`) are acceptable when they offer a clear advantage, such as internal high-volume append-only records.

Composite primary keys are appropriate for genuine association tables and other relationships whose identity is naturally composed of multiple columns.

Do not expose sequential database identifiers merely because an ORM model uses an integer primary key. Resource authorization must never depend on identifier secrecy.

### 3.4 Data Types

Choose database types based on the meaning and expected use of the data.

| Data                         | Recommended type                                        |
| ---------------------------- | ------------------------------------------------------- |
| Identifiers                  | UUID                                                    |
| Large internal identifiers   | BIGINT                                                  |
| Short text                   | VARCHAR / TEXT                                          |
| Boolean flags                | BOOLEAN                                                 |
| Financial amounts            | NUMERIC                                                 |
| Counts                       | INTEGER / BIGINT                                        |
| Timestamps                   | TIMESTAMPTZ                                             |
| Calendar-only dates          | DATE                                                    |
| Structured flexible metadata | JSONB                                                   |
| Enumerated values            | VARCHAR with validation or an appropriate database enum |

Rules:

- Never use floating-point types for financial amounts.
- Use timezone-aware timestamps.
- Avoid storing dates as strings.
- Do not use JSONB as a substitute for properly modeled relational data.
- Use native PostgreSQL enums only when the value set is sufficiently stable to justify their migration-management overhead.
- Avoid unnecessary type conversions in queries.

## 4. Async Database Connection and Session Management

Use one shared asynchronous SQLAlchemy engine and session factory per application process.

The engine must be created during application startup and disposed of during application shutdown.

Use `create_async_engine()` and `async_sessionmaker()`.

Default session configuration should include:

- `expire_on_commit=False` to allow already-loaded attributes to remain accessible after committing.
- Explicit session lifecycle management.
- Appropriate connection-pool configuration.
- No global mutable session shared across requests.

### Session Lifecycle

Each request or independent asynchronous task must use its own `AsyncSession`.

Recommended lifecycle:

1. Create a session for the request.
2. Pass the session to the services that need it.
3. Use repositories to execute database operations.
4. Close the session after request processing.
5. Ensure any active transaction is committed or rolled back appropriately.

The FastAPI database dependency should create and yield a session. It should not silently commit every request.

### Important AsyncSession Rules

- An `AsyncSession` is not safe to share across concurrent asyncio tasks.
- Never use the same session in multiple concurrent operations such as `asyncio.gather()`.
- Each independent concurrent task must obtain its own session.
- Set ORM relationships to `lazy="raise"` by default for async code so accidental implicit I/O fails visibly.
- Load required relationships explicitly using eager-loading strategies such as `selectinload()` or `joinedload()`.
- Avoid returning ORM instances that trigger unexpected database access during serialization.
- Prefer explicit query result handling and response-schema conversion.

## 5. Transaction Management

**Services own transaction boundaries.**

Repositories must not independently commit or roll back transactions.

A service should define the atomic boundary of a business operation, coordinating the required repository calls within that boundary.

For write operations:

- Group logically atomic database changes into one transaction.
- Commit only after all required database operations succeed.
- Roll back the complete transaction when an operation fails.
- Avoid committing after every individual repository operation.

For read operations:

- Use read-only database operations where appropriate.
- Do not introduce unnecessary write transactions.

### Transaction Rules

1. Routers must not own transaction logic.
2. Repositories must not call `commit()` or `rollback()` independently.
3. Services own business-operation transaction boundaries.
4. Do not mix automatic dependency-level commits with service-managed transaction ownership.
5. Account for SQLAlchemy's automatic transaction start when a session is first used.
6. Avoid nested transactions unless savepoint semantics are genuinely required.

### External API Calls

Never hold an open database transaction while waiting for a slow external operation, including:

- LLM inference.
- Email providers.
- Payment gateways.
- File storage.
- Other remote APIs.

When necessary, split an operation into separate database transactions.

For workflows that require reliable coordination between database writes and asynchronous external processing, consider an outbox pattern rather than pretending a database transaction can atomically commit a remote API call.

## 6. Database Integrity and Relationships

Database constraints are the final source of truth for data integrity.

Application-level validation is useful for clear user feedback, but it must not replace database constraints.

Use:

- `NOT NULL` for required values.
- `UNIQUE` for uniqueness requirements.
- `CHECK` for valid row-level value constraints.
- `FOREIGN KEY` for referential integrity.
- Appropriate primary keys.
- Explicit `ON DELETE` behavior.

### External Authentication Identity References

Supabase Auth is the default identity provider, but the application's PostgreSQL database is not assumed to be the same database used internally by Supabase Auth. Local development uses the Docker Compose PostgreSQL service; production may use Supabase Postgres or another managed PostgreSQL provider. Record the production database choice for each application.

Treat the validated JWT `sub` as an external identity subject. By default, either store it in a unique `auth_subject`/`owner_subject` column or map (provider, subject) to an application-owned UUID in an identity mapping table. Use the application-owned UUID for internal foreign keys when an app user table exists.

Create a foreign key to `auth.users` only when the application deliberately uses that same Supabase database and accepts the provider coupling, including its migration and row-level-security implications. Do not assume such a foreign key is available in a provider-independent deployment.

A JWT subject is an external identity value, not automatically the primary key of an app-owned users table.

### Foreign Key Delete Policies

Choose the behavior based on ownership and lifecycle:

| Policy                   | Use when                                                              |
| ------------------------ | --------------------------------------------------------------------- |
| `CASCADE`                | A child record has no independent meaning without its parent          |
| `RESTRICT` / `NO ACTION` | Deleting a parent must not silently destroy important related records |
| `SET NULL`               | The relationship is optional and historical data must be retained     |

Never apply `CASCADE` to every foreign key by default.

### Relationships

- Model relationship ownership explicitly.
- Avoid circular import chains between feature modules.
- Use string-based foreign-key table references where they help avoid import cycles.
- Use appropriate ORM relationship loading strategies.
- Define cascade behavior deliberately.
- Do not load large relationship collections without pagination or a specific reason.

### Cross-Feature Relationships

A feature may reference another feature's database entity through a foreign key when the business relationship requires it.

However, cross-feature relationships must not become excuses for importing another feature's internal repositories or services.

The owning feature remains responsible for its own persistence and business rules.

## 7. Indexing and Query Performance

Create indexes based on actual query patterns.

Common candidates include:

- Foreign keys used frequently in joins.
- Columns used frequently in filtering.
- Columns used for sorting and pagination.
- Unique identifiers and business-level uniqueness constraints.
- Composite indexes for common multi-column query patterns.

Do not index every column.

Indexes improve some reads but also add storage and write overhead.

### Query Conventions

- Select only the columns required by the operation.
- Avoid N+1 query patterns.
- Use eager loading deliberately.
- Use pagination for potentially large collections.
- Avoid returning entire database tables through API endpoints.
- Use SQL aggregation for suitable reporting queries rather than fetching every record into Python.
- Use bulk operations where they are genuinely more efficient.

### Pagination

Offset pagination is acceptable for simple, small and relatively stable result sets.

Cursor-based pagination should be preferred for large datasets, frequently changing collections or feeds where consistent traversal matters.

Pagination conventions and public API response formats are defined in `API.md`.

### Performance Investigation

Do not add indexes based solely on guesses.

For expensive queries, inspect the query plan using PostgreSQL `EXPLAIN` and, where appropriate, `EXPLAIN ANALYZE`.

Measure representative workloads before introducing caching, denormalization or other performance complexity.

## 8. JSONB, Soft Deletes and Audit Data

### JSONB

Use JSONB for genuinely flexible or semi-structured data, such as:

- External provider metadata.
- Variable configuration payloads.
- Event payloads.
- Structured attributes whose shape legitimately varies.

Do not place frequently queried relational fields inside JSONB simply to avoid designing tables.

Validate external JSON payloads before persistence and consider appropriate JSONB indexes only when actual query requirements justify them.

### Soft Deletes

Soft deletion is not the default.

Use it when the product requires recoverability, historical records, auditability or retention policies.

When implemented, define:

- The deletion timestamp or state.
- Which queries automatically exclude deleted records.
- Whether unique constraints must account for deleted records.
- How restoration works.
- Whether permanent deletion is eventually required.
- How related records behave.

Do not implement soft deletion simply because it is common in tutorials.

### Audit Information

Add audit information based on actual product requirements.

Typical fields include:

- `created_at`
- `updated_at`
- `created_by`
- `updated_by`

Not every table requires every field.

For audit-sensitive workflows, consider dedicated audit records rather than relying solely on mutable timestamps.

## 9. Alembic Migrations

Alembic is the authoritative schema migration mechanism.

All production schema changes must be represented by version-controlled migration revisions.

### Migration Workflow

1. Update the SQLAlchemy model.
2. Generate an Alembic migration using autogeneration.
3. Review the generated migration carefully.
4. Correct missing or inaccurate operations manually.
5. Test the migration against PostgreSQL.
6. Verify upgrade and rollback expectations.
7. Commit the migration with the corresponding application changes.

Autogeneration is a starting point, not proof that a migration is correct.

### Mandatory Migration Rules

- Never modify a migration that has already been applied to shared or production databases.
- Create a new migration for subsequent schema changes.
- Give migrations descriptive revision messages.
- Review column types, defaults, nullability and constraints.
- Review indexes and foreign keys.
- Pay particular attention to native enum changes and data migrations.
- Keep data transformation logic separate from ordinary schema changes when appropriate.
- Do not place ordinary application seeding inside schema migrations.
- Test migrations against the actual PostgreSQL engine.

### Async Alembic

The application uses an asynchronous SQLAlchemy engine, while Alembic's migration operations use its synchronous migration API internally.

Configure Alembic's environment using its documented async-engine integration and `run_sync()` pattern.

### Production Migrations

Migrations must run as a deliberate deployment operation.

Do not blindly run `alembic upgrade head` in every application replica during startup.

For deployments with multiple instances:

- Execute migrations once per deployment.
- Ensure application and schema versions remain compatible during rollout.
- Use expand-and-contract migration patterns for changes that cannot safely be applied in one step.
- Back up critical data before destructive schema operations.

## 10. Database Seeding

Seed scripts are optional and project-specific.

Use separate scripts for:

- Development data.
- Demonstration data.
- Required baseline application records.
- Test fixtures.

Seeding must not be confused with database schema migrations.

Rules:

- Seed scripts should be repeatable where possible.
- Avoid creating duplicate records on repeated execution.
- Never insert fake production data accidentally.
- Never reset production data through a development seeder.
- Require explicit safeguards for destructive reset operations.
- Keep large or sensitive test datasets out of source control unless there is a clear reason to include them.

## 11. Testing Standards

Database-related tests must validate the actual behavior of the database and persistence layer.

### Unit Tests

Test pure domain logic without requiring a database.

Examples:

- Business calculations.
- Validation rules.
- Data transformation.
- Domain invariants.

### Integration Tests

Use a dedicated test PostgreSQL database.

Test:

- Repository queries.
- Service transaction behavior.
- Constraint enforcement.
- Foreign key behavior.
- Uniqueness and conflict handling.
- Rollbacks.
- Concurrent operations where relevant.
- Alembic migration execution.

SQLite may be useful for narrowly scoped tests, but it is not a substitute for PostgreSQL integration testing. Database-specific constraints, locking, SQL behavior and types can differ.

### Test Isolation

- Never run tests against production.
- Use isolated test data.
- Ensure failed tests do not leave persistent state behind.
- Use transaction rollback or controlled database cleanup where appropriate.
- Avoid tests that depend on execution order.
- Use separate sessions for independent concurrent tasks.

Migrations must also be tested on a newly initialized database, not only on a developer's existing database.

The detailed testing and CI quality gates are defined in `TESTING.md`.

## 12. Configuration and Secrets

Database configuration must be managed through `pydantic-settings`.

Expected configuration includes:

- Database URL.
- Connection pool configuration when needed.
- Environment-specific database options.
- Optional test database URL.

Rules:

- Keep credentials in environment variables or a managed secrets provider.
- Commit only `.env.example`.
- Never commit production credentials.
- Never print full database connection strings in logs.
- Use separate databases or credentials for development, testing and production.
- Never let test configuration silently fall back to the production database.

Use the SQLAlchemy-compatible asynchronous URL:

`postgresql+asyncpg://...`

Database connection options, TLS and provider-specific pooling settings must follow the selected provider's current documentation.

Do not hard-code provider-specific configuration into generic database code.

## 13. Operational and Architectural Anti-Patterns

The following are prohibited unless an explicit decision justifies them:

- Direct SQL queries inside routers.
- Database access from frontend code.
- Database access directly from domain logic.
- Multiple independent declarative Base classes without a justified separation.
- One global AsyncSession shared by multiple requests or tasks.
- Repository methods that independently commit transactions.
- Holding transactions open across slow network calls.
- Unreviewed autogenerated migrations.
- Editing migrations already applied to shared environments.
- Using SQLite as the sole integration-test database for a PostgreSQL application.
- Blindly cascading deletes across relationships.
- Indexing every column without workload evidence.
- Using JSONB as a replacement for relational modeling.
- Storing financial values as floating-point numbers.
- Creating generic repositories and database abstractions without a concrete need.
- Introducing Redis or database replication prematurely.

## 14. Database Change Checklist

Before merging a database-related feature, verify:

- [ ] SQLAlchemy models follow the project's conventions.
- [ ] All required constraints and foreign keys exist.
- [ ] Relationships and deletion behavior are deliberate.
- [ ] Queries are implemented through the feature's repository.
- [ ] Transaction boundaries are controlled by services.
- [ ] AsyncSession lifecycle and concurrency are correct.
- [ ] Migrations are generated and reviewed.
- [ ] Migration behavior has been tested against PostgreSQL.
- [ ] Appropriate integration tests exist.
- [ ] Sensitive configuration is not committed.
- [ ] Documentation reflects significant schema or architecture decisions.

## 15. Related Documentation

- `ARCHITECTURE.md` — Application architecture and module boundaries.
- `API.md` — API contracts, errors and pagination.
- `TESTING.md` — Testing strategy and quality gates.
- `DECISIONS.md` — Significant database and architectural decisions.

## 16. Official References

- [SQLAlchemy 2.x — Asynchronous I/O](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html)
- [SQLAlchemy — Session Basics](https://docs.sqlalchemy.org/en/20/orm/session_basics.html)
- [Alembic — Asyncio Cookbook](https://alembic.sqlalchemy.org/en/latest/cookbook.html)
- [PostgreSQL — Constraints](https://www.postgresql.org/docs/current/ddl-constraints.html)
- [PostgreSQL — Indexes](https://www.postgresql.org/docs/current/indexes.html)
- [PostgreSQL — Examining Index Usage](https://www.postgresql.org/docs/current/indexes-examine.html)
