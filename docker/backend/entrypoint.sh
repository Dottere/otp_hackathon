#!/bin/sh
set -e

if [ "${RUN_MIGRATIONS:-true}" = "true" ]; then
  /app/.venv/bin/alembic upgrade head
fi

exec "$@"
