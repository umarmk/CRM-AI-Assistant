from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any
from uuid import uuid4

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from sqlmodel import select

from backend.adapters.audit import AuditAdapter
from backend.adapters.crm import DemoCRMAdapter
from backend.adapters.email import EmailDraftAdapter
from backend.adapters.tasks import TaskAdapter
from backend.core.config import Settings
from backend.core.logging import get_logger
from backend.models import (
    EmailDraft,
    ExtractedFactsRecord,
    FollowUpTask,
    Opportunity,
    ProposedChange,
    TranscriptSubmission,
    WorkflowRun,
    utcnow,
)
from backend.schemas.api import ExtractedFacts, ReviewPackage, RunApprovalRequest, RunCreateRequest
from backend.services.analysis import (
    AnalysisService,
    normalize_transcript,
    validate_extracted_facts,
)
from backend.services.diff_builder import build_change_proposals
from backend.services.presentation import (
    build_run_detail,
    list_run_summaries,
    serialize_opportunity_detail,
)
from backend.workflows.state import WorkflowState

logger = get_logger(__name__)

SqliteSaverType: Any | None

try:
    from langgraph.checkpoint.sqlite import SqliteSaver as SqliteSaverType
except ImportError:  # pragma: no cover
    SqliteSaverType = None


class WorkflowRunner:
    # Build the workflow runner and attach the adapters each step depends on.
    def __init__(self, settings: Settings, session_factory) -> None:
        self.settings = settings
        self.session_factory = session_factory
        self.crm_adapter = DemoCRMAdapter()
        self.task_adapter = TaskAdapter()
        self.email_adapter = EmailDraftAdapter()
        self.audit_adapter = AuditAdapter()
        self.analysis_service = AnalysisService(settings)
        self._checkpoint_connection: sqlite3.Connection | None = None
        self.graph = self._build_graph()

    # Prefer durable SQLite checkpoints and fall back to memory when unavailable.
    def _build_checkpointer(self) -> Any:
        if SqliteSaverType is not None:
            path = Path(self.settings.workflow_checkpointer_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            self._checkpoint_connection = sqlite3.connect(path, check_same_thread=False)
            return SqliteSaverType(self._checkpoint_connection)
        return InMemorySaver()

    # Define the end-to-end LangGraph pipeline and its approval pause point.
    def _build_graph(self):
        builder = StateGraph(WorkflowState)
        builder.add_node("normalize_input", self.normalize_input)
        builder.add_node("retrieve_context", self.retrieve_context)
        builder.add_node("extract_facts", self.extract_facts)
        builder.add_node("validate_facts", self.validate_facts)
        builder.add_node("build_diff", self.build_diff)
        builder.add_node("generate_artifacts", self.generate_artifacts)
        builder.add_node("prepare_review", self.prepare_review)
        builder.add_node("approval_interrupt", self.approval_interrupt)
        builder.add_node("execute_approved_actions", self.execute_approved_actions)
        builder.add_node("write_audit_log", self.write_audit_log)
        builder.add_node("finalize_run", self.finalize_run)

        builder.add_edge(START, "normalize_input")
        builder.add_edge("normalize_input", "retrieve_context")
        builder.add_edge("retrieve_context", "extract_facts")
        builder.add_edge("extract_facts", "validate_facts")
        builder.add_edge("validate_facts", "build_diff")
        builder.add_edge("build_diff", "generate_artifacts")
        builder.add_edge("generate_artifacts", "prepare_review")
        builder.add_edge("prepare_review", "approval_interrupt")
        builder.add_edge("approval_interrupt", "execute_approved_actions")
        builder.add_edge("execute_approved_actions", "write_audit_log")
        builder.add_edge("write_audit_log", "finalize_run")
        builder.add_edge("finalize_run", END)
        return builder.compile(checkpointer=self._build_checkpointer())

    # Scope LangGraph checkpoints by workflow thread id.
    def _config_for_thread(self, thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}}

    # Rehydrate extracted facts from the serialized workflow state.
    def _facts_from_state(self, state: WorkflowState) -> ExtractedFacts:
        return ExtractedFacts.model_validate(state["extracted_facts"])

    # Rehydrate the CRM context snapshot from the serialized workflow state.
    def _opportunity_from_state(self, state: WorkflowState) -> Opportunity:
        return Opportunity.model_validate(state["crm_context"])

    # Convert the persisted CRM snapshot into the detail schema used by analysis.
    def _opportunity_detail_from_state(self, state: WorkflowState):
        return serialize_opportunity_detail(self._opportunity_from_state(state))

    # Create a new workflow run, persist the transcript, and kick off the graph.
    def start_run(self, payload: RunCreateRequest):
        with self.session_factory() as session:
            opportunity = self.crm_adapter.get_opportunity(session, payload.opportunity_id)
            if opportunity is None:
                raise LookupError("Opportunity not found.")

            submission = TranscriptSubmission(
                id=f"trn_{uuid4().hex[:12]}",
                opportunity_id=payload.opportunity_id,
                source_type=payload.source_type,
                source_filename=payload.source_filename,
                content=payload.transcript,
            )
            run = WorkflowRun(
                id=f"run_{uuid4().hex[:12]}",
                opportunity_id=payload.opportunity_id,
                transcript_submission_id=submission.id,
                thread_id=f"thread_{uuid4().hex[:16]}",
                status="queued",
            )
            session.add(submission)
            session.add(run)
            self.audit_adapter.record(
                session,
                run.id,
                "run_created",
                actor="system",
                payload={"source_type": payload.source_type},
            )
            session.commit()
            run_id = run.id
            thread_id = run.thread_id

        try:
            self.graph.invoke(
                {
                    "workflow_run_id": run_id,
                    "opportunity_id": payload.opportunity_id,
                    "transcript_submission_id": submission.id,
                    "raw_transcript": payload.transcript,
                    "status": "queued",
                },
                config=self._config_for_thread(thread_id),
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Workflow start failed for %s", run_id)
            self._mark_run_failed(run_id, str(exc))
            raise RuntimeError("Workflow execution failed.") from exc

        return self.get_run_detail(run_id)

    # Resume a paused run with the reviewer decision captured in the UI.
    def approve_run(self, run_id: str, payload: RunApprovalRequest):
        with self.session_factory() as session:
            run = session.get(WorkflowRun, run_id)
            if run is None:
                raise LookupError("Workflow run not found.")
            if run.status in {"completed", "rejected", "failed"}:
                raise RuntimeError("This workflow run is already finalized.")
            if run.status != "awaiting_approval":
                raise ValueError("This workflow run is not waiting for approval.")
            thread_id = run.thread_id

        try:
            self.graph.invoke(
                Command(resume=payload.model_dump(mode="json")),
                config=self._config_for_thread(thread_id),
            )
        except Exception as exc:  # noqa: BLE001
            logger.exception("Workflow approval failed for %s", run_id)
            self._mark_run_failed(run_id, str(exc))
            raise RuntimeError("Workflow approval failed.") from exc

        return self.get_run_detail(run_id)

    # Return the fully assembled run detail used by the review screen.
    def get_run_detail(self, run_id: str):
        with self.session_factory() as session:
            detail = build_run_detail(session, run_id)
            if detail is None:
                raise LookupError("Workflow run not found.")
            return detail

    # Return history-friendly summaries for all workflow runs.
    def list_runs(self):
        with self.session_factory() as session:
            return list_run_summaries(session)

    # Normalize and validate the raw transcript before any analysis begins.
    def normalize_input(self, state: WorkflowState) -> WorkflowState:
        normalized = normalize_transcript(state["raw_transcript"])
        if not normalized:
            raise ValueError("Transcript must not be empty.")
        if len(normalized) > self.settings.transcript_max_chars:
            raise ValueError("Transcript exceeds the maximum allowed size.")

        with self.session_factory() as session:
            run = session.get(WorkflowRun, state["workflow_run_id"])
            if run is not None:
                run.normalized_transcript = normalized
                run.status = "processing"
                run.updated_at = utcnow()
                self.audit_adapter.record(
                    session,
                    run.id,
                    "workflow_started",
                    actor="system",
                    payload={"transcript_length": len(normalized)},
                )
                session.commit()

        return {"normalized_transcript": normalized, "status": "processing"}

    # Load the current CRM record so the model can reason against existing state.
    def retrieve_context(self, state: WorkflowState) -> WorkflowState:
        with self.session_factory() as session:
            opportunity = self.crm_adapter.get_opportunity(session, state["opportunity_id"])
            if opportunity is None:
                raise LookupError("Opportunity not found.")
            context = serialize_opportunity_detail(opportunity).model_dump(mode="json")
        return {"crm_context": context}

    # Extract summary and structured facts from the normalized transcript.
    def extract_facts(self, state: WorkflowState) -> WorkflowState:
        opportunity = self._opportunity_detail_from_state(state)
        result = self.analysis_service.extract(opportunity, state["normalized_transcript"])
        return {
            "summary": result.summary,
            "extracted_facts": result.facts.model_dump(mode="json"),
        }

    # Turn missing or risky facts into reviewer-facing warning flags.
    def validate_facts(self, state: WorkflowState) -> WorkflowState:
        facts = self._facts_from_state(state)
        return {"validation_flags": validate_extracted_facts(facts)}

    # Compare extracted facts with CRM state to produce candidate field changes.
    def build_diff(self, state: WorkflowState) -> WorkflowState:
        opportunity = self._opportunity_from_state(state)
        facts = self._facts_from_state(state)
        changes = build_change_proposals(opportunity, facts)
        return {"proposed_changes": [item.model_dump(mode="json") for item in changes]}

    # Generate follow-up tasks and an email draft after the CRM diff is known.
    def generate_artifacts(self, state: WorkflowState) -> WorkflowState:
        opportunity = self._opportunity_detail_from_state(state)
        facts = self._facts_from_state(state)
        review = ReviewPackage.model_validate(
            {
                "summary": state["summary"],
                "extracted_facts": facts.model_dump(mode="json"),
                "validation_flags": state["validation_flags"],
                "proposed_changes": state["proposed_changes"],
                "tasks": [],
                "email_draft": {
                    "id": "eml_placeholder",
                    "subject": "",
                    "body": "",
                    "rationale": "",
                },
            }
        )
        artifacts = self.analysis_service.generate_artifacts(
            opportunity,
            state["normalized_transcript"],
            review.extracted_facts,
            review.proposed_changes,
        )
        return {
            "proposed_tasks": [item.model_dump(mode="json") for item in artifacts.tasks],
            "proposed_email": artifacts.email_draft.model_dump(mode="json"),
        }

    # Combine all intermediate outputs into the review package shown in the UI.
    def prepare_review(self, state: WorkflowState) -> WorkflowState:
        review = ReviewPackage.model_validate(
            {
                "summary": state["summary"],
                "extracted_facts": state["extracted_facts"],
                "validation_flags": state["validation_flags"],
                "proposed_changes": state["proposed_changes"],
                "tasks": state["proposed_tasks"],
                "email_draft": state["proposed_email"],
            }
        )
        return {"review_package": review.model_dump(mode="json")}

    # Persist artifacts and pause execution until a human review decision arrives.
    def approval_interrupt(self, state: WorkflowState) -> WorkflowState:
        review = ReviewPackage.model_validate(state["review_package"])
        self._persist_review_artifacts(state["workflow_run_id"], review)
        approval_decision = interrupt(review.model_dump(mode="json"))
        return {"approval_decision": approval_decision}

    # Apply only the changes, tasks, and email edits the reviewer approved.
    def execute_approved_actions(self, state: WorkflowState) -> WorkflowState:
        request = RunApprovalRequest.model_validate(state["approval_decision"])
        with self.session_factory() as session:
            run = session.get(WorkflowRun, state["workflow_run_id"])
            if run is None:
                raise LookupError("Workflow run not found.")

            opportunity = session.get(Opportunity, run.opportunity_id)
            if opportunity is None:
                raise LookupError("Opportunity not found.")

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
            email_draft = session.exec(
                select(EmailDraft).where(EmailDraft.workflow_run_id == run.id)
            ).first()

            change_decisions = {item.id: item for item in request.changes}
            task_decisions = {item.id: item for item in request.tasks}

            field_updates: list[dict] = []
            task_results: list[dict] = []

            # Default missing per-item decisions to approved when the overall decision is approve.
            for change in changes:
                decision = change_decisions.get(change.id)
                approved = request.decision == "approve" and (decision.approved if decision else True)
                if approved:
                    final_value = ((decision.edited_value if decision else None) or change.proposed_value).strip()
                    result = self.crm_adapter.apply_change(opportunity, change, final_value)
                    change.edited_value = decision.edited_value if decision else None
                    change.status = "approved" if result["status"] in {"applied", "skipped"} else "rejected"
                else:
                    change.status = "rejected"
                    result = {"change_id": change.id, "field_name": change.field_name, "status": "rejected"}
                field_updates.append(result)

            # Tasks can also be edited inline before they are applied.
            for task in tasks:
                task_decision = task_decisions.get(task.id)
                approved = request.decision == "approve" and (
                    task_decision.approved if task_decision else True
                )
                if approved:
                    result = self.task_adapter.apply(
                        task,
                        approved=True,
                        title=task_decision.edited_title if task_decision else None,
                        description=task_decision.edited_description if task_decision else None,
                        due_label=task_decision.edited_due_label if task_decision else None,
                    )
                else:
                    result = self.task_adapter.apply(
                        task,
                        approved=False,
                        title=None,
                        description=None,
                        due_label=None,
                    )
                task_results.append(result)

            # The email draft is optional, so only apply it when one exists.
            email_result = None
            if email_draft is not None:
                email_request = request.email
                approved = request.decision == "approve" and (email_request.approved if email_request else True)
                email_result = self.email_adapter.apply(
                    email_draft,
                    approved=approved,
                    subject=email_request.subject if email_request else None,
                    body=email_request.body if email_request else None,
                )

            if request.decision == "approve":
                opportunity.last_summary = state["summary"]
                opportunity.last_contacted_at = utcnow()

            session.commit()

        execution_results = {
            "field_updates": field_updates,
            "tasks": task_results,
            "email": email_result,
        }
        return {"execution_results": execution_results}

    # Record the approval payload and execution outcome in the audit log.
    def write_audit_log(self, state: WorkflowState) -> WorkflowState:
        with self.session_factory() as session:
            self.audit_adapter.record(
                session,
                state["workflow_run_id"],
                "approval_received",
                actor=state["approval_decision"].get("reviewer_name", "Demo Reviewer"),
                payload=state["approval_decision"],
            )
            self.audit_adapter.record(
                session,
                state["workflow_run_id"],
                "execution_finished",
                actor="system",
                payload=state["execution_results"],
            )
            session.commit()
        return {}

    # Mark the workflow run as completed or rejected once execution finishes.
    def finalize_run(self, state: WorkflowState) -> WorkflowState:
        request = RunApprovalRequest.model_validate(state["approval_decision"])
        final_status = "rejected" if request.decision == "reject" else "completed"

        with self.session_factory() as session:
            run = session.get(WorkflowRun, state["workflow_run_id"])
            if run is None:
                raise LookupError("Workflow run not found.")
            run.status = final_status
            run.summary = state["summary"]
            run.validation_flags = state["validation_flags"]
            run.approval_payload = request.model_dump(mode="json")
            run.execution_results = state["execution_results"]
            run.completed_at = utcnow()
            run.updated_at = utcnow()
            session.commit()

        return {"status": final_status}

    # Replace prior pending artifacts so each run keeps only the latest review package.
    def _persist_review_artifacts(self, run_id: str, review: ReviewPackage) -> None:
        with self.session_factory() as session:
            run = session.get(WorkflowRun, run_id)
            if run is None:
                raise LookupError("Workflow run not found.")

            run.summary = review.summary
            run.validation_flags = review.validation_flags
            run.review_package = review.model_dump(mode="json")
            run.status = "awaiting_approval"
            run.updated_at = utcnow()

            existing_facts = session.exec(
                select(ExtractedFactsRecord).where(ExtractedFactsRecord.workflow_run_id == run.id)
            ).first()
            if existing_facts is None:
                existing_facts = ExtractedFactsRecord(
                    id=f"ext_{uuid4().hex[:12]}",
                    workflow_run_id=run.id,
                    facts=review.extracted_facts.model_dump(mode="json"),
                )
                session.add(existing_facts)
            else:
                existing_facts.facts = review.extracted_facts.model_dump(mode="json")
                existing_facts.updated_at = utcnow()

            # Regenerate artifacts from scratch so reviewer edits never mix with stale rows.
            for change in session.exec(select(ProposedChange).where(ProposedChange.workflow_run_id == run.id)):
                session.delete(change)
            for task in session.exec(select(FollowUpTask).where(FollowUpTask.workflow_run_id == run.id)):
                session.delete(task)
            existing_email = session.exec(
                select(EmailDraft).where(EmailDraft.workflow_run_id == run.id)
            ).first()
            if existing_email is not None:
                session.delete(existing_email)

            for change in review.proposed_changes:
                session.add(
                    ProposedChange(
                        id=change.id,
                        workflow_run_id=run.id,
                        opportunity_id=run.opportunity_id,
                        field_name=change.field_name,
                        label=change.label,
                        current_value=change.current_value,
                        proposed_value=change.proposed_value,
                        confidence=change.confidence,
                        evidence_snippet=change.evidence_snippet,
                        rationale=change.rationale,
                        status="pending",
                    )
                )

            for task in review.tasks:
                session.add(
                    FollowUpTask(
                        id=task.id,
                        workflow_run_id=run.id,
                        opportunity_id=run.opportunity_id,
                        title=task.title,
                        description=task.description,
                        due_label=task.due_label,
                        owner_name=task.owner_name,
                        rationale=task.rationale,
                        evidence_snippet=task.evidence_snippet,
                        confidence=task.confidence,
                        status="pending",
                    )
                )

            session.add(
                EmailDraft(
                    id=review.email_draft.id,
                    workflow_run_id=run.id,
                    opportunity_id=run.opportunity_id,
                    subject=review.email_draft.subject,
                    body=review.email_draft.body,
                    rationale=review.email_draft.rationale,
                    status="pending",
                )
            )

            self.audit_adapter.record(
                session,
                run.id,
                "review_prepared",
                actor="system",
                payload={"change_count": len(review.proposed_changes), "task_count": len(review.tasks)},
            )
            session.commit()

    # Move the run into a failed state when any workflow step raises unexpectedly.
    def _mark_run_failed(self, run_id: str, error_message: str) -> None:
        with self.session_factory() as session:
            run = session.get(WorkflowRun, run_id)
            if run is None:
                return
            run.status = "failed"
            run.error_message = error_message[:500]
            run.updated_at = utcnow()
            self.audit_adapter.record(
                session,
                run.id,
                "workflow_failed",
                actor="system",
                payload={"error_message": run.error_message},
            )
            session.commit()
