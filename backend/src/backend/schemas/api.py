from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


# Base response/request model that forbids undeclared fields across the API.
class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


# Structured value plus evidence and confidence for an extracted fact.
class FactValue(StrictModel):
    value: str = "unknown"
    evidence: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    rationale: str = ""


# Canonical set of facts the analysis layer extracts from each transcript.
class ExtractedFacts(StrictModel):
    meeting_outcome: str = "Unknown"
    customer_goals: list[str] = Field(default_factory=list)
    pain_points: list[str] = Field(default_factory=list)
    budget_status: FactValue = Field(default_factory=FactValue)
    timeline: FactValue = Field(default_factory=FactValue)
    decision_maker: FactValue = Field(default_factory=FactValue)
    next_step: FactValue = Field(default_factory=FactValue)
    next_step_due: FactValue = Field(default_factory=FactValue)
    risk_level: FactValue = Field(default_factory=FactValue)
    competitor: FactValue = Field(default_factory=FactValue)
    stage_signal: FactValue = Field(default_factory=FactValue)
    sentiment: str = "mixed"
    open_questions: list[str] = Field(default_factory=list)


# Reviewer-facing representation of a single suggested CRM field edit.
class ProposedChangeItem(StrictModel):
    id: str
    field_name: str
    label: str
    current_value: str
    proposed_value: str
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_snippet: str
    rationale: str
    status: str = "pending"
    edited_value: str | None = None


# Reviewer-facing task proposal generated from the meeting transcript.
class TaskProposal(StrictModel):
    id: str
    title: str
    description: str
    due_label: str
    owner_name: str
    rationale: str
    evidence_snippet: str
    confidence: float = Field(ge=0.0, le=1.0)
    status: str = "pending"
    approved_title: str | None = None
    approved_description: str | None = None
    approved_due_label: str | None = None


# Reviewer-facing outbound email draft generated from the run context.
class EmailDraftProposal(StrictModel):
    id: str
    subject: str
    body: str
    rationale: str
    status: str = "pending"
    approved_subject: str | None = None
    approved_body: str | None = None


# Complete package presented to the human reviewer before any write executes.
class ReviewPackage(StrictModel):
    summary: str
    extracted_facts: ExtractedFacts
    validation_flags: list[str] = Field(default_factory=list)
    proposed_changes: list[ProposedChangeItem] = Field(default_factory=list)
    tasks: list[TaskProposal] = Field(default_factory=list)
    email_draft: EmailDraftProposal


# Lightweight opportunity shape used in list views and nested workflow responses.
class OpportunitySummary(StrictModel):
    id: str
    account_name: str
    opportunity_name: str
    owner_name: str
    stage: str
    amount: int
    budget_status: str
    timeline_status: str
    decision_maker: str
    next_step: str
    risk_level: str
    competitor: str
    last_summary: str


# Expanded opportunity response used on the detail page and workflow context.
class OpportunityDetail(OpportunitySummary):
    notes: list[str] = Field(default_factory=list)
    last_contacted_at: datetime | None = None


# API response shape for seeded sample transcripts.
class TranscriptScenarioResponse(StrictModel):
    id: str
    title: str
    opportunity_id: str
    transcript: str
    expected_outcomes: list[str] = Field(default_factory=list)


# Serialized audit log entry returned with workflow details.
class AuditEntryResponse(StrictModel):
    id: str
    actor: str
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


# Condensed workflow run view used by the history board.
class WorkflowRunSummary(StrictModel):
    id: str
    opportunity_id: str
    opportunity_name: str
    account_name: str
    status: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    change_count: int = 0
    task_count: int = 0
    applied_count: int = 0
    trace_url: str | None = None


# Full workflow run payload used by the review screen.
class WorkflowRunDetail(StrictModel):
    id: str
    opportunity: OpportunitySummary
    status: str
    transcript: str
    normalized_transcript: str | None = None
    summary: str | None = None
    validation_flags: list[str] = Field(default_factory=list)
    extracted_facts: ExtractedFacts | None = None
    proposed_changes: list[ProposedChangeItem] = Field(default_factory=list)
    tasks: list[TaskProposal] = Field(default_factory=list)
    email_draft: EmailDraftProposal | None = None
    review_package: ReviewPackage | None = None
    approval_payload: dict[str, Any] | None = None
    execution_results: dict[str, Any] | None = None
    audit_entries: list[AuditEntryResponse] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None = None
    trace_url: str | None = None


class HubSpotDealPreview(StrictModel):
    properties: dict[str, str]


class HubSpotNotePreview(StrictModel):
    body: str


class HubSpotTaskPreview(StrictModel):
    local_task_id: str
    subject: str
    body: str
    due_label: str
    owner_id: str


class HubSpotExportPreview(StrictModel):
    workflow_run_id: str
    deal: HubSpotDealPreview
    note: HubSpotNotePreview
    tasks: list[HubSpotTaskPreview] = Field(default_factory=list)


class HubSpotObjectResult(StrictModel):
    id: str
    url: str


class HubSpotTaskResult(HubSpotObjectResult):
    local_task_id: str


class HubSpotExportResult(StrictModel):
    workflow_run_id: str
    status: Literal["succeeded", "failed", "pending"]
    deal: HubSpotObjectResult | None = None
    note: HubSpotObjectResult | None = None
    tasks: list[HubSpotTaskResult] = Field(default_factory=list)
    error_message: str | None = None
    exported_at: datetime | None = None


# Request payload for starting a transcript analysis run.
class RunCreateRequest(StrictModel):
    opportunity_id: str
    transcript: str
    source_type: Literal["pasted", "meeting_notes", "uploaded_text"] = "pasted"
    source_filename: str | None = None

    @field_validator("transcript")
    @classmethod
    # Reject empty transcript submissions before the workflow starts.
    def validate_transcript(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Transcript must not be empty.")
        return cleaned


# Per-change reviewer decision captured during approval.
class ChangeDecision(StrictModel):
    id: str
    approved: bool = True
    edited_value: str | None = None


# Per-task reviewer decision captured during approval.
class TaskDecision(StrictModel):
    id: str
    approved: bool = True
    edited_title: str | None = None
    edited_description: str | None = None
    edited_due_label: str | None = None


# Reviewer decision for the generated email draft.
class EmailDecision(StrictModel):
    approved: bool = True
    subject: str | None = None
    body: str | None = None


# Payload used to resume the paused workflow after human review.
class RunApprovalRequest(StrictModel):
    decision: Literal["approve", "reject"] = "approve"
    reviewer_name: str = "Demo Reviewer"
    review_notes: str | None = None
    changes: list[ChangeDecision] = Field(default_factory=list)
    tasks: list[TaskDecision] = Field(default_factory=list)
    email: EmailDecision | None = None


# Minimal health-check response returned by the backend.
class HealthResponse(StrictModel):
    status: Literal["ok"] = "ok"
    environment: str
