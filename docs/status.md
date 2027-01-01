# EstiGraph AI — Project Status

> Update this file at the end of each milestone/PR so new sessions can resume without re-exploring the repo.

**Snapshot:** `main` @ `7aa3584`  
**Last updated:** `2026-12-30`  
**Target milestone:** OTP Bank IT Hackathon 2026 Finals — Live Demo (`2027-01-21`)

---

## Architecture Summary

Zero-LLM-Math 3-layer neuro-symbolic pipeline backed by **PostgreSQL 18 + `pgvector`** (sync SQLAlchemy 2.0 + `psycopg[binary]` v3, 2 schemas: `app`, `rag`), **FastAPI** (`backend/`), and **Vue 3 + Vite + Tailwind v4** (`frontend/`):

- `ProjectInput` → **Layer 1** (AI WBS + Pre-Mortem Critic) → `Layer1Payload`
- `Layer1Payload` → **Layer 2** (Hybrid RAG + `log1p` ML + `MAPIE` CQR) → `Layer2Payload`
- `(ProjectInput, Layer2Payload)` → **Layer 3** (DAG + CPM/RCPSP + 10k MC + VoI) → `EstimationResult`

Deep references: @docs/schemas.md · @docs/database.md · @docs/invariants.md

---

## Completed

- [x] Monorepo, branch protection, GitHub Actions CI (`ruff`, `pyright`, `pytest`, ESLint, Vite build, Docker smoke build), PR-title check, Gitleaks, non-blocking CodeQL.
- [x] Pydantic v2 contracts (`backend/src/otp_hackathon/schemas/`) + unit tests (`backend/tests/test_schemas.py`).
- [x] PostgreSQL 18 + `pgvector` Docker Compose (`db` → `backend` with entrypoint auto-migrations → `frontend`), minimal `docker/postgres/init.sql`, sync SQLAlchemy 2.0 ORM models (`app` & `rag`), 2-schema Alembic + initial migration (`7c0525f165ea`), `GET /api/health/db`, ER docs (`docs/database.md`), DB unit & integration tests (PR `#14`).
- [x] Basic Vue 3 spec-upload form skeleton (`frontend/src/components/{SpecInputForm,WbsResultView}.vue`).
- [x] AI context files (`AGENTS.md`, `.agents/rules/*.md`, `docs/status.md`).

---

## In Progress / Active Branches

- `origin/feature/1Layer/WBS` — Layer 1 work (unmerged; verify status/owner before editing Layer 1 files).

---

## Open Tasks (Backlog)

### Layer 1 — AI WBS + Pre-Mortem Critic
- [ ] Generic LLM router (local `Ollama`/`vLLM` default + cloud backend support).
- [ ] Triage agent (5-axis ambiguity, `complexity_tier`, `detected_gaps`, `clarification_candidates`).
- [ ] WBS Decomposer (role-aware, no hour estimates) + Pre-Mortem Critic + `rag.checklists` seed data.

### Layer 2 — Hybrid RAG + Statistical Calibration
- [ ] Verify Python 3.13 wheel compatibility and add ML deps (`numpy`, `scipy`, `scikit-learn`, `lightgbm`, `mapie`, `joblib`, `httpx`).
- [ ] Idempotent `JOSSE` + filtered `TAWOS` ingest script (IQR outlier flag, leakage-free `train`/`cal`/`test` split, local `BAAI/bge-m3` 1024d embeddings).
- [ ] Hybrid retriever (HNSW cosine + `'english'` FTS + RRF, `WHERE split = 'train' AND is_outlier = FALSE`).
- [ ] Feature extractor + `log1p` LightGBM/Ridge + `MAPIE` CQR (3 quantiles, cold-start fallback, `O <= M <= P` clamping).
- [ ] Official metrics module (`SA`/`MARP0`, `MAE`, `MdAE`, `Pred(25)`, `PICP`, `PINAW`, `Winkler`) + `app.model_runs` persistence.
- [ ] Feedback sync service (`app.tasks.actual_hours` → `rag.historical_issues` `'user_feedback'`, batch recalibration via FastAPI `BackgroundTasks`).

### Layer 3 — Deterministic Math Engine
- [ ] `NetworkX` DAG sanitizer (cycle breaking, topological sort, transitive reduction).
- [ ] Exact CPM + role-constrained RCPSP (`capacity = 1` + warning fallback for unknown roles).
- [ ] `N = 10,000` correlated Beta-PERT Monte Carlo + `HistogramBins` (`EffortSummary` vs `MakespanSummary`).
- [ ] VoI question ranker (Spearman/variance contribution) + synthetic `CalibratedWBS` unit tests.

### API & Frontend Integration
- [ ] FastAPI endpoints for estimation runs, VoI re-runs (`parent_run_id`), feedback submission, and benchmark results (optional SSE progress stream).
- [ ] Align `frontend/src/services/wbsApi.js` and views with canonical `ProjectInput` / `EstimationResult` contracts.
- [ ] Build Gantt chart, P10–P90 histograms, Scope-Shock diff view, and Benchmark view.

---

## Session Handoff Notes / Open Questions

- **Confirm:** `frontend/src/services/wbsApi.js` currently hardcodes `const API_BASE = "http://backend:6969"` and calls `POST /api/v1/wbs/decompose` with `FormData` fields (`project_title`, `prompt`, `file`) and response keys (`complexity`, `source === 'critic'`, `critic_findings`, `clarifying_questions`), which do not match `vite.config.js`/`nginx.conf` `/api/` proxy routing or the canonical `ProjectInput`/`EstimationResult` JSON schemas.
- **Confirm:** Embedding runtime choice for Layer 2 (`Ollama` `bge-m3` vs. `sentence-transformers`) and availability/location of raw `JOSSE` / `TAWOS` datasets.
- **Confirm:** Current state of `origin/feature/1Layer/WBS` and who owns Layer 2 vs. Layer 3 next.
