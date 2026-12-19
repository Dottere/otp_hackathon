FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-install-project --no-dev

COPY src/ ./src/

RUN uv sync --frozen --no-dev

ENV BACKEND_PORT=6969
EXPOSE 6969

CMD ["uv", "run", "--no-dev", "otp-hackathon"]
