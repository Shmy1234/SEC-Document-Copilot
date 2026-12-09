# SQL (PostgreSQL)

Used by: DropQueue (transactional core), Rota, CatalogLift, Onboard (persistence).

## Toolchain
| Purpose | Tool | Setting |
|---|---|---|
| Engine | PostgreSQL 16 in the devcontainer and as a CI service container | same major version everywhere |
| Migrations | the project's migration tool (`sqlx migrate` for Rust, Alembic for Python, `node-pg-migrate` for Node) | forward-only, numbered, committed |
| Format and lint | SQLFluff with the `postgres` dialect | `sqlfluff lint` in CI once `.sql` files exist |
| Tests | integration tests against a real PostgreSQL, created and dropped per run | no mocks of the database for persistence logic |

## Design idioms
- Constraints live in the database: `NOT NULL`, `CHECK`, `UNIQUE`, foreign keys, exclusion constraints. The application never relies on being the only writer.
- Keys: surrogate `bigint generated always as identity` or UUIDv7; natural unique keys as `UNIQUE` constraints.
- Money and quantities as `numeric` or integer minor units, never floating point. Timestamps as `timestamptz` in UTC.
- Idempotency: an `idempotency_key` unique per client operation; `INSERT ... ON CONFLICT DO NOTHING RETURNING` to make retries safe.
- Concurrency: choose the isolation level per transaction and write it in the ADR; use `SELECT ... FOR UPDATE SKIP LOCKED` for work queues; retry serialization failures with bounded backoff.
- Every query is parameterized; no string concatenation of values.
- Indexes justified by a query and an `EXPLAIN (ANALYZE, BUFFERS)` result recorded in the PR.
- Repositories (ports) hide SQL from the domain; SQL lives in adapter modules or `.sql` files.

## Avoid
`SELECT *` in application code, implicit casts, `FLOAT` for money, unbounded queries without `LIMIT`, long transactions holding locks across network calls, triggers that hide business logic, SQL comments.

## Sources
PostgreSQL 16 documentation (constraints, transaction isolation, `INSERT ... ON CONFLICT`, `EXPLAIN`), SQLFluff docs.
