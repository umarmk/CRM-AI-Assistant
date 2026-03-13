# Architecture

## System overview

The project is intentionally split into a small number of layers so the end-to-end flow is easy to explain and debug:

- Next.js frontend for opportunity selection, transcript submission, review, and history
- FastAPI API for workflow lifecycle, seeded CRM access, and approval endpoints
- LangGraph workflow for stateful orchestration and human approval interrupts
- SQLModel persistence for demo CRM records, workflow artifacts, and audit logs
- A typed settings layer that controls runtime behavior, including OpenAI request configuration, through `CRM_AI_...` environment variables

## Runtime flow

```mermaid
flowchart LR
    UI["Next.js UI"] --> API["FastAPI API"]
    API --> WF["LangGraph Workflow"]
    WF --> CRM["Demo CRM Adapter"]
    WF --> TASKS["Task Adapter"]
    WF --> EMAIL["Email Adapter"]
    WF --> AUDIT["Audit Adapter"]
    API --> DB["SQLModel / SQLite or Postgres"]
    CRM --> DB
    TASKS --> DB
    EMAIL --> DB
    AUDIT --> DB
```

## Workflow nodes

```mermaid
flowchart TD
    A["Normalize input"] --> B["Retrieve opportunity context"]
    B --> C["Extract structured facts"]
    C --> D["Validate facts"]
    D --> E["Build CRM diff"]
    E --> F["Generate tasks and email"]
    F --> G["Prepare review package"]
    G --> H["Interrupt for human approval"]
    H --> I["Execute approved actions"]
    I --> J["Write audit log"]
    J --> K["Finalize run"]
```

## Configuration model

Backend configuration now flows through a single typed `Settings` object:

- all backend environment variables are namespaced with the `CRM_AI_` prefix to avoid collisions with machine-level variables such as `DEBUG`
- CSV-style values like `CRM_AI_FRONTEND_ORIGINS` and `CRM_AI_TRUSTED_HOSTS` are parsed explicitly instead of relying on JSON-in-env formatting
- if `CRM_AI_DATABASE_URL` is unset, the backend uses the built-in local SQLite database under `./.data`
- Docker still uses Postgres through an explicit `CRM_AI_DATABASE_URL`

This means local development remains zero-setup by default, while deployment-oriented environments can override the same settings surface without code changes.

## LLM call design

Prompt construction and runtime model settings are intentionally split:

- prompt text lives in `backend/src/backend/prompts/templates.py`
- request execution lives in `backend/src/backend/services/analysis.py`
- model behavior knobs live in `backend/src/backend/core/config.py`

The OpenAI provider now builds request options from typed settings instead of hard-coded values. The current settings surface includes:

- model name
- timeout
- extraction max output tokens
- artifact max output tokens
- extraction temperature
- artifact temperature
- extraction reasoning effort
- artifact reasoning effort

The two OpenAI calls are configured differently on purpose:

- structured fact extraction is treated as the higher-effort task and uses `reasoning_effort=medium`
- task and email drafting is treated as the lighter task and uses `reasoning_effort=low`

The provider also contains model-aware compatibility logic:

- GPT-5 family models receive `reasoning_effort`
- GPT-5 family models do not receive `temperature` on this Chat Completions path
- token limits are sent via `max_completion_tokens` because the current implementation uses `client.chat.completions.parse(...)`

If the OpenAI call fails or no API key is configured, the backend falls back to the deterministic heuristic provider so the demo remains functional offline.

## Key implementation choices

- The LLM layer never writes to the database directly. It only returns validated structures.
- Approval payloads are typed and replay-safe, so duplicate approvals do not produce duplicate writes.
- Evidence snippets and rationales are persisted alongside every proposed CRM change.
- The backend defaults to SQLite for zero-friction local setup, while Docker uses Postgres to match the intended production shape more closely.
- OpenAI request parameters are centralized in the settings layer rather than scattered inside service code.
- Backend env vars are prefixed with `CRM_AI_` to reduce operational surprises from shell or IDE environment leakage.
- Audit logs are the primary trace surface in the MVP. `trace_url` is kept nullable for future LangSmith deep links.
