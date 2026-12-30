---
trigger: model_decision
description: "Apply when designing, implementing, or evaluating Layer 1 (LLM Triage/WBS/Pre-Mortem Critic), Layer 2 (Hybrid RAG + ML/MAPIE CQR calibration + feedback loop), Layer 3 (NetworkX DAG, CPM/RCPSP, correlated Monte Carlo, VoI ranking), or backtesting/benchmarking."
---

# AI & Neuro-Symbolic Pipeline Rules

Cross-reference `@docs/invariants.md` and `@docs/schemas.md` before changing layer behavior.

## Layer 1 — AI WBS + Pre-Mortem Critic (`ProjectInput` → `Layer1Payload`)
- Route calls through a generic LLM router supporting both local (`Ollama`/`vLLM`, local-first default) and cloud backends; never hardcode a single provider.
- Dynamically inject `TeamConstraints.roles` keys into the WBS Decomposer prompt.
- Strictly forbid hour estimates in Layer 1 (`RawTaskNode`) to avoid anchoring bias.
- Harden the draft WBS against an external banking/SDLC checklist (`rag.checklists`); mark inserted tasks with `added_by_critic=True` and propagate `checklist_applied` and `critic_summary` through to `EstimationResult`.

## Layer 2 — Hybrid RAG + Statistical Calibration (`Layer1Payload` → `Layer2Payload`)
- Corpus: public `JOSSE` + `timespent > 0` filtered `TAWOS` + closed `user_feedback` in `rag.historical_issues`. Never use commercial `ISBSG` data.
- Retrieval: Hybrid search combining local `BAAI/bge-m3` (1024d) HNSW cosine similarity + `'english'` FTS (`search_tsv`) + RRF. During training, calibration, and evaluation, strictly filter `WHERE split = 'train' AND is_outlier = FALSE` (and exclude the row itself for `train` queries) to prevent data leakage.
- Cold-start fallback: when best similarity falls below threshold, set `is_cold_start=True`, widen the interval, and append an explicit warning.
- Calibration: train lightweight ML (LightGBM or Ridge) in `log1p(timespent)` space + `MAPIE` CQR across 3 quantiles (`q_low`, `q_med`, `q_high`). After inverting `log1p`, enforce `O = max(0.5, O)` and `M = clip(M, O, P)` before constructing `PertEstimate`.
- Feedback loop: backend service inserts closed `actual_hours` as `user_feedback` immediately; run ML + MAPIE recalibration in batch via FastAPI `BackgroundTasks` (not online per record, not Celery/RabbitMQ).

## Layer 3 — Deterministic Math Engine (`(ProjectInput, Layer2Payload)` → `EstimationResult`)
- `NetworkX`: break cycles (record in `cycles_broken`), topologically sort, and apply transitive reduction.
- Scheduling: run exact CPM + role-constrained RCPSP once on Most Likely hours (Gantt + slack), then fast heuristic RCPSP inside `N = 10,000` correlated Beta-PERT Monte Carlo trials.
- Unknown role fallback: never raise `KeyError` if a task's `role` is absent from `TeamConstraints.roles`; default to `capacity = 1` and record a warning.
- Reproducibility: if `ProjectInput.seed is None`, derive deterministically via SHA-256 (masked for Postgres `BIGINT`). If `correlation_rho is None`, use `min(0.95, 0.30 + 0.35 * ambiguity.overall)`. Persist `seed_used` and `model_version`.
- VoI ranking: rank clarifying questions by Spearman rank correlation / variance contribution (`delta_hours_saved`) with no extra LLM call.

## Backtesting & Metrics
- Store official evaluation runs in `app.model_runs`: `SA` (Langdon exact `MARP0`), `MAE`, `MdAE`, `Pred(25)`, `PICP`, `PINAW`, `Winkler`.
- Do not use `MMRE` as a decision metric. Compare against a naive single-shot AI baseline on the held-out `test` split.
