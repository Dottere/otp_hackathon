FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ENV BACKEND_PORT=6969

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project --no-dev

COPY src/ ./src/
COPY alembic.ini ./
COPY alembic/ ./alembic/

RUN uv sync --frozen --no-dev

COPY --from=docker-backend --chmod=755 entrypoint.sh /app/entrypoint.sh

EXPOSE ${BACKEND_PORT}

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["/app/.venv/bin/otp-hackathon"]
