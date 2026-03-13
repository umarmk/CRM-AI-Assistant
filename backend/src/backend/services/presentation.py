from __future__ import annotations

from sqlalchemy import desc
from sqlmodel import Session, select

from backend.models import (
    AuditLog,
    EmailDraft,
    ExtractedFactsRecord,
    FollowUpTask,
    Opportunity,
    ProposedChange,
    TranscriptSubmission,
    WorkflowRun,
)
from backend.sample_data.transcripts import TRANSCRIPT_SCENARIOS
from backend.schemas.api import (
    AuditEntryResponse,
    EmailDraftProposal,
    ExtractedFacts,
    OpportunityDetail,
    OpportunitySummary,
    ProposedChangeItem,
    ReviewPackage,
    TaskProposal,
    TranscriptScenarioResponse,
    WorkflowRunDetail,
    WorkflowRunSummary,
)


# Convert a database opportunity row into the list-view API shape.
def serialize_opportunity(opportunity: Opportunity) -> OpportunitySummary:
    return OpportunitySummary(
        id=opportunity.id,
        account_name=opportunity.account_name,
        opportunity_name=opportunity.opportunity_name,
        owner_name=opportunity.owner_name,
        stage=opportunity.stage,
        amount=opportunity.amount,
        budget_status=opportunity.budget_status,
        timeline_status=opportunity.timeline_status,
        decision_maker=opportunity.decision_maker,
        next_step=opportunity.next_step,
        risk_level=opportunity.risk_level,
        competitor=opportunity.competitor,
        last_summary=opportunity.last_summary,
    )


# Expand the list-view shape with notes and last-contact metadata.
def serialize_opportunity_detail(opportunity: Opportunity) -> OpportunityDetail:
    return OpportunityDetail(
        **serialize_opportunity(opportunity).model_dump(),
        notes=opportunity.notes,
        last_contacted_at=opportunity.last_contacted_at,
    )


# Return the seeded transcript scenarios in API response form.
def serialize_scenarios() -> list[TranscriptScenarioResponse]:
    return [TranscriptScenarioResponse.model_validate(item) for item in TRANSCRIPT_SCENARIOS]


# Assemble the compact history-card view for a single workflow run.
def build_run_summary(session: Session, run: WorkflowRun) -> WorkflowRunSummary:
    opportunity = session.get(Opportunity, run.opportunity_id)
    changes = list(session.exec(select(ProposedChange).where(ProposedChange.workflow_run_id == run.id)))
    tasks = list(session.exec(select(FollowUpTask).where(FollowUpTask.workflow_run_id == run.id)))
    applied_count = sum(
        1
        for item in [*changes, *tasks]
        if getattr(item, "status", "pending") in {"approved", "applied"}
    )
    return WorkflowRunSummary(
        id=run.id,
        opportunity_id=run.opportunity_id,
        opportunity_name=opportunity.opportunity_name if opportunity else run.opportunity_id,
        account_name=opportunity.account_name if opportunity else run.opportunity_id,
        status=run.status,
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=run.completed_at,
        change_count=len(changes),
        task_count=len(tasks),
        applied_count=applied_count,
        trace_url=run.trace_url,
    )


# Hydrate every persisted artifact needed by the review workbench.
def build_run_detail(session: Session, run_id: str) -> WorkflowRunDetail | None:
    run = session.get(WorkflowRun, run_id)
    if run is None:
        return None

    opportunity = session.get(Opportunity, run.opportunity_id)
    transcript_submission = session.get(TranscriptSubmission, run.transcript_submission_id)
    facts_row = session.exec(
        select(ExtractedFactsRecord).where(ExtractedFactsRecord.workflow_run_id == run.id)
    ).first()
    changes = list(
        session.exec(
            select(ProposedChange)
            .where(ProposedChange.workflow_run_id == run.id)
            .order_by("created_at")
        )
    )
    tasks = list(
        session.exec(
            select(FollowUpTask)
            .where(FollowUpTask.workflow_run_id == run.id)
            .order_by("created_at")
        )
    )
    email_draft = session.exec(select(EmailDraft).where(EmailDraft.workflow_run_id == run.id)).first()
    audit_entries = list(
        session.exec(
            select(AuditLog)
            .where(AuditLog.workflow_run_id == run.id)
            .order_by("created_at")
        )
    )

    extracted_facts = ExtractedFacts.model_validate(facts_row.facts) if facts_row else None
    proposed_changes = [
        ProposedChangeItem(
            id=item.id,
            field_name=item.field_name,
            label=item.label,
            current_value=item.current_value,
            proposed_value=item.proposed_value,
            confidence=item.confidence,
            evidence_snippet=item.evidence_snippet,
            rationale=item.rationale,
            status=item.status,
            edited_value=item.edited_value,
        )
        for item in changes
    ]
    task_items = [
        TaskProposal(
            id=item.id,
            title=item.title,
            description=item.description,
            due_label=item.due_label,
            owner_name=item.owner_name,
            rationale=item.rationale,
            evidence_snippet=item.evidence_snippet,
            confidence=item.confidence,
            status=item.status,
            approved_title=item.approved_title,
            approved_description=item.approved_description,
            approved_due_label=item.approved_due_label,
        )
        for item in tasks
    ]
    email_item = (
        EmailDraftProposal(
            id=email_draft.id,
            subject=email_draft.subject,
            body=email_draft.body,
            rationale=email_draft.rationale,
            status=email_draft.status,
            approved_subject=email_draft.approved_subject,
            approved_body=email_draft.approved_body,
        )
        if email_draft
        else None
    )
    # Fall back to a synthetic review package so the UI can still render partial runs.
    review_package = (
        ReviewPackage.model_validate(run.review_package)
        if run.review_package
        else (
            ReviewPackage(
                summary=run.summary or "",
                extracted_facts=extracted_facts or ExtractedFacts(),
                validation_flags=run.validation_flags,
                proposed_changes=proposed_changes,
                tasks=task_items,
                email_draft=email_item
                or EmailDraftProposal(
                    id="eml_missing",
                    subject="Draft unavailable",
                    body="",
                    rationale="No email draft has been generated yet.",
                ),
            )
        )
    )

    # Keep the response stable even if the related opportunity record is missing.
    if opportunity is None:
        placeholder_opportunity = OpportunitySummary(
            id=run.opportunity_id,
            account_name=run.opportunity_id,
            opportunity_name=run.opportunity_id,
            owner_name="Unknown",
            stage="Unknown",
            amount=0,
            budget_status="Unknown",
            timeline_status="Unknown",
            decision_maker="Unknown",
            next_step="Unknown",
            risk_level="Unknown",
            competitor="Unknown",
            last_summary="",
        )
    else:
        placeholder_opportunity = serialize_opportunity(opportunity)

    return WorkflowRunDetail(
        id=run.id,
        opportunity=placeholder_opportunity,
        status=run.status,
        transcript=transcript_submission.content if transcript_submission else "",
        normalized_transcript=run.normalized_transcript,
        summary=run.summary,
        validation_flags=run.validation_flags,
        extracted_facts=extracted_facts,
        proposed_changes=proposed_changes,
        tasks=task_items,
        email_draft=email_item,
        review_package=review_package,
        approval_payload=run.approval_payload,
        execution_results=run.execution_results,
        audit_entries=[
            AuditEntryResponse(
                id=entry.id,
                actor=entry.actor,
                event_type=entry.event_type,
                payload=entry.payload,
                created_at=entry.created_at,
            )
            for entry in audit_entries
        ],
        created_at=run.created_at,
        updated_at=run.updated_at,
        completed_at=run.completed_at,
        trace_url=run.trace_url,
    )


# Return workflow runs newest-first for the run history page.
def list_run_summaries(session: Session) -> list[WorkflowRunSummary]:
    runs = list(session.exec(select(WorkflowRun).order_by(desc("created_at"))))
    return [build_run_summary(session, run) for run in runs]
