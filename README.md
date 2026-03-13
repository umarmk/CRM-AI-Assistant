# Call-to-CRM AI Assistant

Call-to-CRM AI Assistant reads a sales call transcript, suggests CRM updates, drafts follow-up tasks and an email, and waits for human approval before applying any changes.

It is designed to make post-call CRM work faster without allowing the model to write directly to the CRM.

<img width="1401" height="857" alt="image" src="https://github.com/user-attachments/assets/708385c9-b0c4-4d7c-98c1-c94bedaac61b" />


## What it does

- accepts a pasted transcript, meeting notes, or a plain text upload
- loads the current opportunity from a seeded demo CRM
- extracts structured meeting facts
- compares extracted facts against the current CRM record
- proposes evidence-backed CRM field updates
- drafts follow-up tasks and a follow-up email
- pauses for human review and approval
- applies only approved changes
- stores audit history for each run

## Core workflow

1. Select an opportunity.
2. Paste a transcript or load a sample transcript.
3. Run the review workflow.
4. Inspect the summary, extracted facts, proposed CRM changes, tasks, and email draft.
5. Approve, edit, or reject the proposed actions.
6. Review the final run history and audit trail.

## Architecture

- Frontend: Next.js, TypeScript, Tailwind CSS
- Backend: FastAPI, LangGraph, SQLModel, Pydantic Settings
- Package management: `uv` for the backend, `npm` for the frontend
- Persistence: SQLite by default, Postgres in Docker
- LLM provider: OpenAI when configured, heuristic fallback when no API key is present

For more detail, see [docs/architecture.md](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/docs/architecture.md).

## Repository layout

```text
backend/   FastAPI API, workflow orchestration, persistence, tests
frontend/  Next.js review UI
docker/    Dockerfiles for backend and frontend
docs/      Architecture and evaluation notes
```

## Requirements

- Python 3.11+
- Node.js 22+
- `uv`
- `npm`

## Local setup

### 1. Configure the backend

Copy [backend/.env.example](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/backend/.env.example) to `backend/.env`.

Important notes:

- backend env vars use the `CRM_AI_` prefix
- if `CRM_AI_DATABASE_URL` is unset, the backend uses a local SQLite database in `./.data`
- if `CRM_AI_OPENAI_API_KEY` is unset, the backend falls back to a deterministic heuristic extractor

Common backend settings:

- `CRM_AI_OPENAI_MODEL`
- `CRM_AI_OPENAI_TIMEOUT_SECONDS`
- `CRM_AI_OPENAI_EXTRACTION_MAX_OUTPUT_TOKENS`
- `CRM_AI_OPENAI_ARTIFACT_MAX_OUTPUT_TOKENS`
- `CRM_AI_OPENAI_EXTRACTION_REASONING_EFFORT`
- `CRM_AI_OPENAI_ARTIFACT_REASONING_EFFORT`
- `CRM_AI_FRONTEND_ORIGINS`
- `CRM_AI_TRUSTED_HOSTS`

### 2. Configure the frontend

Copy [frontend/.env.example](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/frontend/.env.example) to `frontend/.env.local`.

The main frontend setting is:

- `NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000`

### 3. Start the backend

```bash
cd backend
uv sync --all-groups
uv run --no-sync backend
```

The API starts on `http://127.0.0.1:8000`.

### 4. Start the frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

The UI starts on `http://localhost:3000`.

## Docker

To run the full stack with Docker:

```bash
docker compose up --build
```

This starts:

- Postgres 16
- the backend on `http://localhost:8000`
- the frontend on `http://localhost:3000`

The backend service in [docker-compose.yml](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/docker-compose.yml) is configured with the same `CRM_AI_` environment variable scheme as local development.

## OpenAI behavior

When OpenAI is enabled:

- extraction uses a structured response schema
- extraction is configured as the higher-effort task
- task and email drafting are configured as lower-effort tasks
- GPT-5 family models receive `reasoning_effort`
- GPT-5 family models do not receive `temperature` on the current Chat Completions path

If OpenAI is unavailable or returns an error, the backend falls back to the built-in heuristic provider so the app remains usable.

## API overview

Main backend routes:

- `GET /api/health`
- `GET /api/opportunities`
- `GET /api/opportunities/{opportunity_id}`
- `GET /api/sample-transcripts`
- `GET /api/workflows/runs`
- `GET /api/workflows/runs/{run_id}`
- `POST /api/workflows/runs`
- `POST /api/workflows/runs/{run_id}/approve`

In non-production environments, API docs are available at:

- `http://127.0.0.1:8000/docs`

## Safety and operational behavior

- the model does not write directly to the database
- all writes go through typed adapters
- approval is required before CRM changes, tasks, or email drafts are applied
- each run stores audit entries and execution results
- write endpoints are rate-limited
- trusted hosts and security headers are enabled on the backend

## Testing and checks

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

## Demo data

The application ships with:

- seeded opportunities in the demo CRM
- curated transcript scenarios for successful, ambiguous, blocked, competitive, and no-change cases

This makes it easy to exercise the review workflow repeatedly without needing a live CRM integration.

## Current scope

Included:

- transcript-to-review workflow
- evidence-backed CRM suggestions
- approval and execution flow
- run history and audit trail
- local SQLite workflow
- Docker-based Postgres workflow

Not included (Next Phase):

- real CRM integrations
- real email sending
- audio transcription
- background workers
- multi-user access control

## Additional docs

- [docs/architecture.md](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/docs/architecture.md)
- [docs/evaluation.md](/C:/Users/umarm/codex-projects/CRM-AI-Assistant/docs/evaluation.md)
