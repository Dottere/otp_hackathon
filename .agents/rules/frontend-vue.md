---
trigger: glob
globs:
  - "frontend/**"
---

# Frontend (Vue 3 + Vite + Tailwind) Conventions

- **Stack:** Vue 3 (`<script setup>`), Vite 6, Tailwind CSS v4 (`@tailwindcss/vite`), ESLint 9 flat config (`eslint-plugin-vue` `flat/essential`).
- **Commands (run from `frontend/`):** `npm ci`, `npm run lint`, `npm run build` (both `lint` and `build` run in CI).
- **API routing:** Both `frontend/vite.config.js` and `frontend/nginx.conf` proxy `/api/` to the backend (`http://backend:${BACKEND_PORT}`). Browser-side `fetch()` calls should use relative `/api/...` URLs rather than Docker-internal hostnames (`http://backend:6969`), which are unreachable from a user's browser.
- **Backend contract alignment:** Target the canonical Pydantic v2 schemas in `@docs/schemas.md`:
  - Separate **Total Person-Hours / Cost** (`effort_summary`) from **Calendar Makespan / Time-to-Market** (`makespan_summary`).
  - Render distributions from pre-binned `HistogramBins` (`bin_edges`, `counts`).
  - Visually distinguish Critic-added tasks (`added_by_critic`), surface `voi_questions` ranked by `delta_hours_saved`, and display `warnings` (e.g., cold-start or unknown-role fallback).
