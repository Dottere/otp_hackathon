# EstiGraph AI

[![CodeQL](https://github.com/Dottere/otp_hackathon/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/Dottere/otp_hackathon/actions/workflows/github-code-scanning/codeql)
[![CI](https://github.com/Dottere/otp_hackathon/actions/workflows/main.yml/badge.svg)](https://github.com/Dottere/otp_hackathon/actions/workflows/main.yml)
![Python](https://img.shields.io/badge/Python-3.14+-3776AB?style=flat-square&logo=python&logoColor=white)
![uv](https://img.shields.io/badge/uv-package%20manager-DE5FE9?style=flat-square&logo=uv&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![OTP Hackathon](https://img.shields.io/badge/OTP%20IT%20Hackathon%202026-Finals-0B4F2B?style=flat-square)

**Hybrid Neuro-Symbolic Software Effort Estimation & Scheduling Engine**  
Built by team **Gemini Backend** (*Balogh Tamás, Vadász Zsolt, Tran Duy Dat*) for **OTP Bank IT Hackathon 2026 — Finals (Topic 2: AI-Driven Resource Estimation)**.

---

## Overview

**EstiGraph AI** turns a brief or full project specification into an auditable software delivery plan:

- **Role-aware Work Breakdown Structure (WBS)** hardened with a **Pre-Mortem Critic** (banking/SDLC checklist catching commonly missed tasks such as testing, DB migrations, error handling, and audit logging).
- **Historical Grounding & Calibrated Uncertainty** via Hybrid RAG (`PostgreSQL + pgvector` over real time-logged Jira datasets such as **JOSSE** and **TAWOS**), log-space ML estimation (`log1p`), and **MAPIE Conformal Calibration (CQR)** producing asymmetric `PERT (O, M, P)` estimates.
- **Deterministic Scheduling & Risk Simulation (Zero LLM Math):** `NetworkX` DAG sanitization & transitive reduction, `CPM` + role-constrained `RCPSP` scheduling, `N = 10,000` correlated Beta-PERT Monte Carlo simulation (separating **Total Person-Hours / Cost** from **Calendar Makespan / Time-to-Market**), and **Value-of-Information (VoI)** question ranking.
- **Backtesting & Validation:** Reproducible evaluation against real logged hours (`SA`, `MAE`, `MdAE`, `Pred(25)`, `PICP`, `PINAW`, `Winkler Score`) compared to naive baselines.

> **Core Principle:** LLMs handle only text understanding and structured decomposition; all arithmetic, calibration, graph validation, and scheduling run deterministically with formal mathematics.

---

## Architecture

![EstiGraph AI Architecture](docs/architecture.svg)

---

## Quick Start

### Prerequisites
- [uv](https://docs.astral.sh/uv/) (Python package & environment manager)
- [Docker](https://www.docker.com/) & Docker Compose

### 1. Environment Configuration
Copy the example environment file and fill in the required local credentials/API keys:

```bash
cp .env.example .env
```

*(Never commit `.env` or API keys to the repository.)*

### 2. Start Services with Docker Compose
Start the full stack (`db` → `backend` → `frontend`):

```bash
docker compose up --build -d
```

On startup, the `backend` container runs `docker/backend/entrypoint.sh`, which applies pending Alembic migrations (`alembic upgrade head`) before launching Uvicorn, and `frontend` waits until `backend` passes its `/api/health` healthcheck. To skip migrations (e.g., for one-off commands), set `RUN_MIGRATIONS=false`:

```bash
docker compose run --rm -e RUN_MIGRATIONS=false backend /app/.venv/bin/python --version
```

Verify the API and database connection:

```bash
curl http://localhost:${BACKEND_PORT:-6969}/api/health/db
```

Rebuild only the frontend container after UI changes:

```bash
docker compose up --build -d frontend
```

### 3. Run Locally with `uv` (Database in Docker)
Start only PostgreSQL 18 + `pgvector` in Docker (`docker/postgres/init.sql` bootstraps the `vector` extension and the `app`/`rag` schemas automatically on first start):

```bash
docker compose up -d db
```

Then sync dependencies, apply Alembic migrations, and start the backend from `backend/`:

```bash
cd backend
uv sync --dev
uv run alembic upgrade head
uv run otp-hackathon
```

Run checks & tests (`test_db_integration.py` runs automatically when `db` is up):

```bash
cd backend
uv run ruff check .
uv run ruff format --check .
uv run pyright src
uv run pytest -v
```

## Documentation
- [Database Architecture & ER Diagram](docs/database.md)
- [Pydantic v2 Data Contracts](docs/schemas.md)
- [System Invariants & Constraints](docs/invariants.md)

---

## Development Workflow

We follow a protected monorepo workflow:

1. **`main` is protected** — no direct pushes or force pushes.
2. Create a feature branch from `main`:
   ```bash
   git checkout -b feature/<short-description>
   ```
3. Open a **Pull Request** targeting `main`.
4. Merging requires:
   - Passing CI checks (linting, typechecks, tests)
   - **At least 1 team member review**
   - Squash & merge preferred

---

## Project Status

- [x] Architecture & subsystem contracts designed (Finals Top 10 proposal)
- [x] Monorepo, Docker Compose, PostgreSQL 18 + pgvector & Alembic foundation
- [ ] Layer 1: AI WBS Decomposer + Pre-Mortem Critic (`Pydantic v2`)
- [ ] Layer 2: Hybrid RAG (`JOSSE` / `TAWOS`) + `MAPIE` CQR Calibrator
- [ ] Layer 3: Deterministic `NetworkX` DAG + `CPM/RCPSP` + Correlated Monte Carlo + `VoI`
- [ ] Interactive Frontend (Gantt, P10–P90 distributions, Scope-Shock, Backtest view)
