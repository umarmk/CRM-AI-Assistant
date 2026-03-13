# Architecture

## System overview

The project is intentionally split into a small number of layers so the end-to-end flow is easy to explain and debug:

- Next.js frontend for opportunity selection, transcript submission, review, and history
- FastAPI API for workflow lifecycle, seeded CRM access, and approval endpoints
- LangGraph workflow for stateful orchestration and human approval interrupts
- SQLModel persistence for demo CRM records, workflow artifacts, and audit logs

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

## Key implementation choices

- The LLM layer never writes to the database directly. It only returns validated structures.
- Approval payloads are typed and replay-safe, so duplicate approvals do not produce duplicate writes.
- Evidence snippets and rationales are persisted alongside every proposed CRM change.
- The backend defaults to SQLite for zero-friction local setup, while Docker uses Postgres to match the intended production shape more closely.
- Audit logs are the primary trace surface in the MVP. `trace_url` is kept nullable for future LangSmith deep links.
