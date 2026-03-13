from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FactValue(StrictModel):
    value: str = "unknown"
    evidence: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    rationale: str = ""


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


class EmailDraftProposal(StrictModel):
    id: str
    subject: str
    body: str
    rationale: str
    status: str = "pending"
    approved_subject: str | None = None
    approved_body: str | None = None


class ReviewPackage(StrictModel):
    summary: str
    extracted_facts: ExtractedFacts
    validation_flags: list[str] = Field(default_factory=list)
    proposed_changes: list[ProposedChangeItem] = Field(default_factory=list)
    tasks: list[TaskProposal] = Field(default_factory=list)
    email_draft: EmailDraftProposal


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


class OpportunityDetail(OpportunitySummary):
    notes: list[str] = Field(default_factory=list)
    last_contacted_at: datetime | None = None


class TranscriptScenarioResponse(StrictModel):
    id: str
    title: str
    opportunity_id: str
    transcript: str
    expected_outcomes: list[str] = Field(default_factory=list)


class AuditEntryResponse(StrictModel):
    id: str
    actor: str
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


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


class RunCreateRequest(StrictModel):
    opportunity_id: str
    transcript: str
    source_type: Literal["pasted", "meeting_notes", "uploaded_text"] = "pasted"
    source_filename: str | None = None

    @field_validator("transcript")
    @classmethod
    def validate_transcript(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Transcript must not be empty.")
        return cleaned


class ChangeDecision(StrictModel):
    id: str
    approved: bool = True
    edited_value: str | None = None


class TaskDecision(StrictModel):
    id: str
    approved: bool = True
    edited_title: str | None = None
    edited_description: str | None = None
    edited_due_label: str | None = None


class EmailDecision(StrictModel):
    approved: bool = True
    subject: str | None = None
    body: str | None = None


class RunApprovalRequest(StrictModel):
    decision: Literal["approve", "reject"] = "approve"
    reviewer_name: str = "Demo Reviewer"
    review_notes: str | None = None
    changes: list[ChangeDecision] = Field(default_factory=list)
    tasks: list[TaskDecision] = Field(default_factory=list)
    email: EmailDecision | None = None


class HealthResponse(StrictModel):
    status: Literal["ok"] = "ok"
    environment: str
