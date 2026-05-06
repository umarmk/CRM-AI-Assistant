from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


# Generate timezone-aware UTC timestamps for persisted records.
def utcnow() -> datetime:
    return datetime.now(UTC)


# Core CRM opportunity record that the AI workflow reads from and updates.
class Opportunity(SQLModel, table=True):
    __tablename__ = "opportunities"

    id: str = Field(primary_key=True, max_length=80)
    account_name: str
    opportunity_name: str
    owner_name: str
    stage: str = Field(default="Discovery")
    amount: int = Field(default=0)
    budget_status: str = Field(default="Unknown")
    timeline_status: str = Field(default="Unknown")
    decision_maker: str = Field(default="Unknown")
    next_step: str = Field(default="Unknown")
    risk_level: str = Field(default="Medium")
    competitor: str = Field(default="None")
    last_summary: str = Field(default="")
    notes: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    last_contacted_at: datetime | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )


# Raw transcript or notes submitted as the source material for a workflow run.
class TranscriptSubmission(SQLModel, table=True):
    __tablename__ = "transcript_submissions"

    id: str = Field(primary_key=True, max_length=80)
    opportunity_id: str = Field(foreign_key="opportunities.id", index=True)
    source_type: str = Field(default="pasted")
    source_filename: str | None = None
    content: str
    created_at: datetime = Field(default_factory=utcnow, nullable=False)


# Top-level workflow execution record used to track status and review state.
class WorkflowRun(SQLModel, table=True):
    __tablename__ = "workflow_runs"

    id: str = Field(primary_key=True, max_length=80)
    opportunity_id: str = Field(foreign_key="opportunities.id", index=True)
    transcript_submission_id: str = Field(
        foreign_key="transcript_submissions.id",
        index=True,
    )
    thread_id: str = Field(index=True, unique=True)
    status: str = Field(default="queued", index=True)
    normalized_transcript: str | None = None
    summary: str | None = None
    validation_flags: list[str] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    review_package: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON, nullable=False),
    )
    approval_payload: dict[str, Any] | None = Field(
        default=None,
        sa_column=Column(JSON, nullable=True),
    )
    execution_results: dict[str, Any] | None = Field(
        default=None,
        sa_column=Column(JSON, nullable=True),
    )
    error_message: str | None = None
    trace_url: str | None = None
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )
    completed_at: datetime | None = None


# HubSpot export state for one post-approval export attempt per completed run.
class HubSpotExport(SQLModel, table=True):
    __tablename__ = "hubspot_exports"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", unique=True, index=True)
    status: str = Field(default="pending", index=True)
    deal_id: str | None = None
    deal_url: str | None = None
    note_id: str | None = None
    note_url: str | None = None
    task_results: list[dict[str, str]] = Field(
        default_factory=list,
        sa_column=Column(JSON, nullable=False),
    )
    error_message: str | None = None
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )
    exported_at: datetime | None = None


# Snapshot of structured facts extracted from the transcript.
class ExtractedFactsRecord(SQLModel, table=True):
    __tablename__ = "extracted_facts"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", unique=True, index=True)
    facts: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON, nullable=False),
    )
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )


# Candidate CRM field update proposed by the workflow before human approval.
class ProposedChange(SQLModel, table=True):
    __tablename__ = "proposed_changes"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", index=True)
    opportunity_id: str = Field(foreign_key="opportunities.id", index=True)
    field_name: str = Field(index=True)
    label: str
    current_value: str
    proposed_value: str
    edited_value: str | None = None
    confidence: float = Field(default=0.0)
    evidence_snippet: str = Field(default="")
    rationale: str = Field(default="")
    status: str = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )


# Follow-up task suggested from the transcript analysis.
class FollowUpTask(SQLModel, table=True):
    __tablename__ = "follow_up_tasks"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", index=True)
    opportunity_id: str = Field(foreign_key="opportunities.id", index=True)
    title: str
    description: str
    due_label: str
    owner_name: str
    rationale: str = Field(default="")
    evidence_snippet: str = Field(default="")
    confidence: float = Field(default=0.0)
    approved_title: str | None = None
    approved_description: str | None = None
    approved_due_label: str | None = None
    status: str = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )


# Draft email artifact generated for reviewer approval.
class EmailDraft(SQLModel, table=True):
    __tablename__ = "email_drafts"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", unique=True, index=True)
    opportunity_id: str = Field(foreign_key="opportunities.id", index=True)
    subject: str
    body: str
    rationale: str = Field(default="")
    approved_subject: str | None = None
    approved_body: str | None = None
    status: str = Field(default="pending", index=True)
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_column_kwargs={"onupdate": utcnow},
        nullable=False,
    )


# Append-only audit trail covering major workflow events.
class AuditLog(SQLModel, table=True):
    __tablename__ = "audit_logs"

    id: str = Field(primary_key=True, max_length=80)
    workflow_run_id: str = Field(foreign_key="workflow_runs.id", index=True)
    actor: str = Field(default="system")
    event_type: str = Field(index=True)
    payload: dict[str, Any] = Field(
        default_factory=dict,
        sa_column=Column(JSON, nullable=False),
    )
    created_at: datetime = Field(default_factory=utcnow, nullable=False)
