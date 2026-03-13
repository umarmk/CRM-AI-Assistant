# Evaluation

## Automated coverage

Current automated checks:

- backend linting with Ruff
- backend type checking with mypy
- backend API and workflow tests with pytest
- frontend linting with ESLint
- frontend unit tests with Vitest
- frontend production build validation with Next.js

## Golden scenarios

The seeded transcript set exists so the workflow can be exercised against repeatable expectations instead of ad hoc demos.

Currently automated:

- `scenario_acme_budget_confirmed`
  - expects confirmed budget
  - expects `Dana Ruiz` as decision maker
  - expects a proposal follow-up artifact
- `scenario_evergreen_no_update`
  - expects no meaningful CRM diff
  - expects low-information validation flags instead of guessed updates

Additional manual/demo scenarios available in `backend/src/backend/sample_data/transcripts.py` cover blocked budget, procurement, competitor mentions, security review, and no-change cases.

## Suggested extensions

- Add browser-level Playwright smoke coverage for the four primary UI routes.
- Add a scenario matrix that compares extracted facts against a richer set of gold labels.
- Wire LangSmith tracing to populate `trace_url` for run history deep links.
