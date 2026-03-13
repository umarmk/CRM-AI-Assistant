# Call-to-CRM AI Assistant

An end-to-end portfolio project that turns sales call transcripts into review-ready CRM updates, follow-up tasks, and a customer email draft. Every write is evidence-backed, typed, and gated behind human approval.

## What it demonstrates

- LangGraph workflow orchestration with an explicit approval interrupt
- Strict Pydantic schemas for extraction, review, and execution payloads
- Typed adapters for CRM changes, tasks, email drafts, and audit logging
- Security-minded defaults: input validation, rate limiting, trusted hosts, security headers, and no direct LLM writes
- Production-oriented tooling: `uv`, FastAPI, Next.js, mypy, Ruff, Vitest, Docker, and GitHub Actions

## Repository layout

```text
backend/   FastAPI API, LangGraph workflow, SQLModel persistence, tests
frontend/  Next.js review UI
docker/    Dockerfiles for backend and frontend
docs/      Architecture and evaluation notes
```

## Quickstart

### 1. Backend

```bash
cd backend
uv sync --all-groups
uv run --no-sync backend
```

The backend defaults to a local SQLite database under `./.data/`. To use Postgres instead, copy `backend/.env.example` to `backend/.env` and set `DATABASE_URL`.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

The UI expects the API at `http://127.0.0.1:8000` unless overridden by `frontend/.env`. Local development is supported from both `http://localhost:3000` and `http://127.0.0.1:3000`.

## Docker

`docker-compose.yml` starts:

- Postgres 16
- the FastAPI backend on `http://localhost:8000`
- the Next.js frontend on `http://localhost:3000`

```bash
docker compose up --build
```

## Verification

Backend:

```bash
cd backend
uv run --no-sync ruff check src tests
uv run --no-sync mypy src
uv run --no-sync pytest
```

Frontend:

```bash
cd frontend
npm run lint
npm run test
npm run build
```

## Notes

- If `OPENAI_API_KEY` is unset, the backend falls back to a deterministic heuristic extractor so the demo still works offline.
- Audit history is stored for every run. The `trace_url` field is reserved for future LangSmith deep links when tracing is enabled.
- The seeded dataset includes 10 opportunities and curated transcript scenarios for repeatable demos and evaluation.
