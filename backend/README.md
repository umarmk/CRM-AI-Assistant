## Backend

FastAPI + LangGraph backend for the Call-to-CRM AI Assistant.

### Run locally

```bash
uv sync --all-groups
uv run --no-sync backend
```

### Checks

```bash
uv run --no-sync ruff check src tests
uv run --no-sync mypy src
uv run --no-sync pytest
```

### Environment

Use `.env.example` as the starting point. The backend defaults to SQLite for local work, but it also supports Postgres through `DATABASE_URL`. Local development accepts frontend requests from both `http://localhost:3000` and `http://127.0.0.1:3000`.
