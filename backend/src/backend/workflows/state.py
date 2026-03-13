from __future__ import annotations

from typing import Any, TypedDict


class WorkflowState(TypedDict, total=False):
    workflow_run_id: str
    opportunity_id: str
    transcript_submission_id: str
    raw_transcript: str
    normalized_transcript: str
    crm_context: dict[str, Any]
    summary: str
    extracted_facts: dict[str, Any]
    validation_flags: list[str]
    proposed_changes: list[dict[str, Any]]
    proposed_tasks: list[dict[str, Any]]
    proposed_email: dict[str, Any]
    review_package: dict[str, Any]
    approval_decision: dict[str, Any]
    execution_results: dict[str, Any]
    status: str
    error_message: str | None
