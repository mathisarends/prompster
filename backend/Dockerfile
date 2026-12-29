FROM python:3.14-slim AS builder

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    git \
    libpq-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

RUN pip install uv

COPY pyproject.toml uv.lock* ./
COPY libs/agent/pyproject.toml libs/agent/README.md* libs/agent/
COPY libs/deck_pdf/pyproject.toml libs/deck_pdf/README.md* libs/deck_pdf/
COPY backend/pyproject.toml backend/README.md* backend/
COPY libs/agent/src libs/agent/src
COPY libs/deck_pdf/src libs/deck_pdf/src
COPY backend/src backend/src

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --package backend

FROM python:3.14-slim AS runtime

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv

COPY libs/agent/src ./libs/agent/src
COPY libs/deck_pdf/src ./libs/deck_pdf/src
COPY backend/src ./backend/src
COPY backend/pyproject.toml ./backend/pyproject.toml
COPY backend/alembic.ini ./backend/alembic.ini
COPY backend/migrations ./backend/migrations
COPY canon.toml ./

ENV PYTHONPATH=/app/backend/src \
    ALEMBIC_CONFIG=/app/backend/alembic.ini \
    PATH="/app/.venv/bin:$PATH" \
    RELOAD=false

EXPOSE 8000

CMD ["sh", "-c", "if [ \"$RELOAD\" = true ]; then set -- --reload --reload-dir backend/src --reload-dir libs/agent/src --reload-dir libs/deck_pdf/src; fi; \
    exec uvicorn backend.main:app --no-access-log --log-level info --host 0.0.0.0 --port 8000 \"$@\""]
