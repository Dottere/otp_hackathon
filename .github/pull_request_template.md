## Summary
<!-- Briefly describe what changed and why. -->

- **Related issue(s):** <!-- Closes #123 / Part of #45 -->
- **Area:** <!-- `layer-1` | `layer-2` | `layer-3` | `db` | `api` | `frontend` | `docker` | `docs` -->

## Changes
- <!-- Key change 1 -->
- <!-- Key change 2 -->

## Contract / Migration Impact
<!-- List any Pydantic schema changes, Alembic revisions, or env var additions — or write "None". -->
- **Schemas / API contracts:** None
- **Database / Alembic:** None
- **Env / Docker:** None

## Verification
<!-- Check what you ran locally (delete N/A lines if preferred). -->
- [ ] Backend: `uv run ruff check . && uv run ruff format --check . && uv run pyright src`
- [ ] Tests: `uv run pytest -v` *(or `-m "not slow"`)*
- [ ] Alembic *(if DB models changed)*: `uv run alembic upgrade head && uv run alembic check`
- [ ] Frontend *(if UI changed)*: `npm run lint && npm run build`
- [ ] Docker *(if Compose/Dockerfile changed)*: `docker compose build` / smoke test
- [ ] Local Ollama / manual test notes: <!-- e.g., N/A or tested with Gemma3:E4B -->

## Review Checklist
- [ ] PR title follows Conventional Commits (`feat`, `fix`, `refactor`, `chore`, `test`, `docs`, `ci`)
- [ ] Respects subsystem invariants (`docs/invariants.md`, Zero-LLM-Math, no committed secrets/`.env`)
- [ ] Docs / AI rules updated where architecture, contracts, or commands changed
