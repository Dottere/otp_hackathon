FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

ARG BACKEND_PORT=6969
ENV BACKEND_PORT=${BACKEND_PORT}

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project --no-dev

COPY src/ ./src/
COPY alembic.ini ./
COPY alembic/ ./alembic/

RUN uv sync --frozen --no-dev

EXPOSE ${BACKEND_PORT}

CMD ["/app/.venv/bin/otp-hackathon"]
