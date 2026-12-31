# EstiGraph AI — Agent Instructions

**EstiGraph AI** is a hybrid neuro-symbolic software effort estimation and scheduling engine built for **OTP Bank IT Hackathon 2026 — Finals (Topic 2: AI-Driven Resource Estimation)**.

- **Core principle (Zero-LLM-Math):** LLMs only interpret text and emit structured JSON. All arithmetic, statistical calibration, graph sanitization, scheduling, and simulation run deterministically in Python.
- **3-layer contract-first pipeline:** `ProjectInput` → Layer 1 (AI WBS + Pre-Mortem Critic) → `Layer1Payload` → Layer 2 (Hybrid RAG + `log1p` ML + `MAPIE` CQR) → `Layer2Payload` → Layer 3 (`NetworkX` DAG + CPM/RCPSP + correlated Beta-PERT Monte Carlo + VoI) → `EstimationResult`.
- **Out of scope:** Topic 1 (customer/ticket routing), live enterprise Jira/Confluence/SSO/LDAP integration, and distributed brokers/workers (RabbitMQ, Celery, MQTT). Use FastAPI `BackgroundTasks` (and optional SSE) instead.

## Directory Map

```text
.
├── .github/workflows/          # main.yml (CI), pr-title.yml, codeql.yml
├── backend/
│   ├── alembic/                # 2-schema migrations (managed: app, rag)
│   ├── alembic.ini
│   ├── Dockerfile              # Copies src/, alembic.ini, alembic/, entrypoint.sh
│   ├── pyproject.toml          # Python 3.14+, uv_build src-layout
│   ├── src/otp_hackathon/
│   │   ├── __main__.py         # FastAPI app & uvicorn entrypoint
│   │   ├── core/config.py      # Pydantic Settings (POSTGRES_*, SecretStr)
│   │   ├── db/                 # Sync SQLAlchemy 2.0 (base, session, models/{app,rag})
│   │   ├── routes/health.py    # GET /api/health, GET /api/health/db
│   │   └── schemas/            # Canonical Pydantic v2 contracts (inputs, layer1–3)
│   └── tests/                  # test_schemas.py, test_db_models.py, test_db_integration.py
├── docker/
│   ├── backend/entrypoint.sh   # Auto-runs alembic upgrade head (RUN_MIGRATIONS)
│   └── postgres/init.sql       # Bootstrap ONLY (vector ext + app/rag schemas)
├── docker-compose.yml          # db (pg18) -> backend (healthy) -> frontend
├── docs/                       # database.md, schemas.md, invariants.md, status.md
├── frontend/                   # Vue 3 + Vite 6 + Tailwind v4 + ESLint 9
│   ├── nginx.conf              # Proxies /api/ -> http://backend:${BACKEND_PORT}
│   ├── vite.config.js          # Dev proxy /api -> http://backend:6969
│   └── src/{components,services}/
└── pyrightconfig.json          # Points Pyright at backend/.venv
```

## Exact Commands

```bash
# 1. Environment (never commit .env; Gitleaks runs in CI)
cp .env.example .env

# 2. Docker stack (backend entrypoint auto-runs Alembic migrations)
docker compose up --build -d
docker compose up -d db          # PostgreSQL 18 + pgvector only

# 3. Backend (run from backend/)
cd backend
uv sync --dev
uv run alembic upgrade head
uv run alembic check             # Must report no drift; enforced in CI
uv run otp-hackathon
uv run ruff check .
uv run ruff format --check .
uv run pyright src               # Typechecker is pyright, NEVER mypy
uv run pytest -v                 # CI runs: uv run pytest -v -m "not slow"

# 4. Frontend (run from frontend/)
cd frontend
npm ci
npm run dev
npm run lint
npm run build
```

## Repo-Wide Boundaries & Non-Obvious Rules

- **Git workflow:** `main` is protected. Work on a feature branch → PR → ≥1 review → Squash & merge.
- **PR titles:** `.github/workflows/pr-title.yml` enforces Conventional Commits using only: `feat`, `fix`, `refactor`, `chore`, `test`, `docs`, `ci` (scope optional).
- **Typechecking:** Use `pyright` (`uv run pyright src`); do not reintroduce `mypy`.
- **Imports:** `backend` uses `src`-layout installed as `otp_hackathon`. Always import `otp_hackathon.*`, never `src.otp_hackathon.*`.
- **Free `role` strings:** Roles are normalized lowercase strings everywhere — never replace with a fixed enum.
- **Zero-LLM-Math:** Layer 1 (`RawTaskNode`) must never contain hour fields. Derived fields (`AmbiguityScores.overall`, `PertEstimate.expected_hours`, `PertEstimate.std_dev`) stay deterministic `@computed_field`s.
- **Database stack:** Strictly sync `SQLAlchemy 2.0 + psycopg[binary]` v3 (no `asyncpg`). Postgres image pinned to `pgvector/pgvector:pg18` everywhere (Compose and CI), with PG18 volume mount `/var/lib/postgresql` (never `/var/lib/postgresql/data`).
- **Migrations:** `docker/postgres/init.sql` only creates the `vector` extension and `app`/`rag` schemas. Never edit Alembic migrations already merged to `main`; always add a new revision.
- **Scope discipline:** Do not run `git push` or alter CI/branch protection unless explicitly requested.

## Deeper Documentation

- @docs/invariants.md — Mandatory subsystem invariants across Layers 1–3, backtesting, and feedback.
- @docs/schemas.md — Canonical Pydantic v2 contracts and validation rules.
- @docs/database.md — PostgreSQL 18 + `pgvector` ER diagram, indexes, and Alembic commands.
- @docs/status.md — Current architecture snapshot, completed milestones, and open backlog.
- @README.md — Quick start, overview, and team development workflow.
