FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/app/.venv \
    PATH="/app/.venv/bin:${PATH}"

WORKDIR /app

RUN pip install --no-cache-dir uv

COPY backend/pyproject.toml backend/uv.lock backend/README.md ./
RUN mkdir -p /app/.data
RUN uv sync --frozen --no-dev

COPY backend/src ./src

EXPOSE 8000

CMD ["uv", "run", "--no-sync", "backend"]
