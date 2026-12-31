---
trigger: glob
globs: ["backend/src/otp_hackathon/db/**","backend/alembic/**","docker/postgres/**","docker/backend/**","docker-compose.yml"]
---

# Database, PG18 + pgvector & Alembic Conventions

- **Pinned engine & driver:** Always pin `pgvector/pgvector:pg18` (never `latest`) in `docker-compose.yml` and CI. Mount PG18 data at `/var/lib/postgresql` (never `/var/lib/postgresql/data`). Keep the backend purely sync with `SQLAlchemy 2.0 + psycopg[binary]` v3 (no `asyncpg`).
- **Bootstrap vs. migration boundary:** `docker/postgres/init.sql` must contain only:
  1. `CREATE EXTENSION IF NOT EXISTS vector SCHEMA public;`
  2. `CREATE SCHEMA IF NOT EXISTS app;`
  3. `CREATE SCHEMA IF NOT EXISTS rag;`
  All tables, constraints, and indexes are managed exclusively by Alembic (`include_schemas=True`, `version_table_schema="app"`, `MANAGED_SCHEMAS = {"app", "rag"}`).
- **Migration discipline:**
  - Never modify migrations already merged into `main`; always create a new revision (`uv run alembic revision --autogenerate -m "..."`).
  - Inspect generated files for destructive rename diffs (`drop_column`/`add_column` → `alter_column`) and remove unused `import pgvector.sqlalchemy` (`ruff` `F401`) when no vector column changes.
  - Run `uv run ruff check --fix . && uv run ruff format . && uv run alembic upgrade head && uv run alembic check` (CI fails on schema drift).
  - Keep `docker-compose.yml` startup chain: `db (service_healthy)` → `backend (service_healthy)` → `frontend`, with `docker/backend/entrypoint.sh` running `alembic upgrade head` before starting Uvicorn (toggleable via `RUN_MIGRATIONS`).
- **ORM model conventions:**
  - Use PG18 native `uuidv7()` primary keys (`UUIDv7PK`).
  - Never use mutable `{}` or `[]` defaults on `JSONB` columns; use `default=dict`/`default=list` with explicit `server_default=text("'{}'::jsonb")` / `text("'[]'::jsonb")`.
  - `app.estimation_runs.seed_used` is signed 64-bit `BIGINT`; mask SHA-256 derived seeds to `<= (1 << 63) - 1` (or `<= (1 << 31) - 1` if also passed to 32-bit ML RNGs).
  - `rag.historical_issues.embedding` is fixed `Vector(1024)` (`BAAI/bge-m3`) with HNSW `vector_cosine_ops`.
  - `rag.historical_issues.search_tsv` is a `STORED` generated column using `'english'` dictionary; Layer 2 FTS queries must also use `'english'`.
  - Enforce `split IN ('train', 'cal', 'test')` and track `is_outlier` for leakage-free retrieval and calibration.
- **Closed feedback loop:** Sync `app.tasks.actual_hours` into `rag.historical_issues` (`source_dataset = 'user_feedback'`) and set `feedback_synced_at` in backend service code — never via a DB trigger.
- **Integration tests:** In `backend/tests/test_db_integration.py`, keep `join_transaction_mode="create_savepoint"` with an outer transaction rollback so intentional `IntegrityError` tests leave the DB clean.
