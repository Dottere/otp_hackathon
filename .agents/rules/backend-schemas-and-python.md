---
trigger: glob
globs: ["backend/**/*.py"]
---

# Backend Python, FastAPI & Pydantic v2 Conventions

- **Runtime & tooling:** Python 3.13 (`>=3.13,<3.14`) managed with `uv` (`src`-layout). Always import packages as `otp_hackathon.*`, never `src.otp_hackathon.*`.
- **Checks (run from `backend/`):** `uv run ruff check .`, `uv run ruff format --check .`, and `uv run pyright src`. Use Python 3.13 typing syntax (`Generator[T]`, `X | Y`, `from typing import Self`). Do not reintroduce `mypy`.
- **Pydantic v2 contract rules (`backend/src/otp_hackathon/schemas/`):**
  - Keep `ConfigDict(extra="forbid", str_strip_whitespace=True)` on schema models (or `extra="forbid"` where there are no string fields).
  - Keep `@model_validator(mode="before")` handlers that drop `@computed_field` keys (`overall`, `expected_hours`, `std_dev`) so `model_validate_json` round-trips work under `extra="forbid"`.
  - Keep `StrictInt` on `TeamConstraints.roles` values so booleans (`True` → `1`) are rejected.
  - Keep `from typing import Self` for `@model_validator(mode="after")` return types (avoids Ruff `UP037`/`F821`).
  - Keep `role` as a free, trimmed, lowercase `str` — never convert to a fixed enum.
  - `RawTaskNode` must never carry hour-estimate fields (anchoring-bias prevention).
  - Transfer Monte Carlo distributions as pre-binned `HistogramBins` (`bin_edges`, `counts`), never 10,000 raw floats.
- **FastAPI & config:**
  - Write DB-backed routes as sync `def` endpoints injecting `Annotated[Session, Depends(get_db)]`.
  - `core/config.py` resolves `REPO_ROOT = Path(__file__).resolve().parents[4]`, wraps `postgres_password` in `SecretStr`, and builds `database_url` via `sqlalchemy.URL.create(drivername="postgresql+psycopg", ...)`. Keep dev defaults on `postgres_*` fields so CI and unit tests can import `config` without a `.env` file.
