from __future__ import annotations

from uuid import uuid4

from pydantic import SecretStr
from sqlmodel import Session, select

from backend.adapters.hubspot import HubSpotClient, HubSpotClientError
from backend.core.config import Settings
from backend.core.logging import get_logger
from backend.models import (
    FollowUpTask,
    HubSpotExport,
    Opportunity,
    ProposedChange,
    WorkflowRun,
    utcnow,
)
from backend.schemas.api import (
    HubSpotDealPreview,
    HubSpotExportPreview,
    HubSpotExportResult,
    HubSpotNotePreview,
    HubSpotObjectResult,
    HubSpotTaskPreview,
    HubSpotTaskResult,
)

logger = get_logger(__name__)

STAGE_TO_HUBSPOT = {
    "Discovery": "appointmentscheduled",
    "Qualification": "qualifiedtobuy",
    "Evaluation": "presentationscheduled",
    "Proposal": "decisionmakerboughtin",
    "Negotiation": "contractsent",
    "Closed Won": "closedwon",
    "Closed Lost": "closedlost",
}


class HubSpotExportNotConfigured(RuntimeError):
    pass


class HubSpotExportService:
    def __init__(self, settings: Settings, session_factory) -> None:
        self.settings = settings
        self.session_factory = session_factory
        self.hubspot_client = self._build_client(settings)

    def preview(self, run_id: str) -> HubSpotExportPreview:
        with self.session_factory() as session:
            run, opportunity = self._get_completed_run_context(session, run_id)
            return self._build_preview(session, run, opportunity)

    def export(self, run_id: str) -> HubSpotExportResult:
        self._require_configuration()
        assert self.hubspot_client is not None
        with self.session_factory() as session:
            run, opportunity = self._get_completed_run_context(session, run_id)
            existing = session.exec(
                select(HubSpotExport).where(HubSpotExport.workflow_run_id == run.id)
            ).first()
            if existing is not None and existing.status == "succeeded":
                return self._result_from_record(existing)

            record = existing or HubSpotExport(
                id=f"hex_{uuid4().hex[:12]}",
                workflow_run_id=run.id,
                status="pending",
            )
            if existing is None:
                session.add(record)
            record.status = "pending"
            record.error_message = None
            record.updated_at = utcnow()
            session.commit()

            preview = self._build_preview(session, run, opportunity)
            deal = (
                {"id": record.deal_id, "url": record.deal_url}
                if record.deal_id and record.deal_url
                else None
            )
            note = (
                {"id": record.note_id, "url": record.note_url}
                if record.note_id and record.note_url
                else None
            )
            tasks = list(record.task_results)

        try:
            if deal is None:
                deal = self.hubspot_client.create_deal(preview.deal.properties)
                with self.session_factory() as session:
                    saved = session.exec(
                        select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
                    ).one()
                    saved.deal_id = deal["id"]
                    saved.deal_url = deal["url"]
                    saved.updated_at = utcnow()
                    session.commit()

            if note is None:
                note = self.hubspot_client.create_note(deal_id=deal["id"], body=preview.note.body)
                with self.session_factory() as session:
                    saved = session.exec(
                        select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
                    ).one()
                    saved.note_id = note["id"]
                    saved.note_url = note["url"]
                    saved.updated_at = utcnow()
                    session.commit()

            task_results_by_local_id = {task["local_task_id"]: task for task in tasks}
            for task in preview.tasks:
                if task.local_task_id in task_results_by_local_id:
                    continue
                task_result = {
                    **self.hubspot_client.create_task(
                        deal_id=deal["id"],
                        subject=task.subject,
                        body=task.body,
                        due_label=task.due_label,
                        owner_id=task.owner_id,
                    ),
                    "local_task_id": task.local_task_id,
                }
                tasks.append(task_result)
                task_results_by_local_id[task.local_task_id] = task_result
                with self.session_factory() as session:
                    saved = session.exec(
                        select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
                    ).one()
                    saved.task_results = tasks
                    saved.updated_at = utcnow()
                    session.commit()
        except HubSpotClientError as exc:
            logger.warning("HubSpot export failed for %s: %s", run_id, exc)
            with self.session_factory() as session:
                failed = session.exec(
                    select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
                ).one()
                failed.status = "failed"
                failed.error_message = str(exc)[:500]
                failed.updated_at = utcnow()
                session.commit()
                return self._result_from_record(failed)

        with self.session_factory() as session:
            saved = session.exec(
                select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
            ).one()
            saved.status = "succeeded"
            saved.deal_id = deal["id"]
            saved.deal_url = deal["url"]
            saved.note_id = note["id"]
            saved.note_url = note["url"]
            saved.task_results = tasks
            saved.error_message = None
            saved.exported_at = utcnow()
            saved.updated_at = utcnow()
            session.commit()

        with self.session_factory() as session:
            persisted = session.exec(
                select(HubSpotExport).where(HubSpotExport.workflow_run_id == run_id)
            ).one()
            return self._result_from_record(persisted)

    def _require_configuration(self) -> None:
        token = self.settings.hubspot_access_token
        if token is None or not token.get_secret_value().strip() or not self.settings.hubspot_owner_id:
            raise HubSpotExportNotConfigured("HubSpot export is not configured.")

    def _build_preview(
        self,
        session: Session,
        run: WorkflowRun,
        opportunity: Opportunity,
    ) -> HubSpotExportPreview:
        owner_id = self.settings.hubspot_owner_id or ""
        changes = list(
            session.exec(
                select(ProposedChange)
                .where(ProposedChange.workflow_run_id == run.id)
                .where(ProposedChange.status == "approved")
                .order_by("created_at")
            )
        )
        tasks = list(
            session.exec(
                select(FollowUpTask)
                .where(FollowUpTask.workflow_run_id == run.id)
                .where(FollowUpTask.status == "approved")
                .order_by("created_at")
            )
        )
        description = run.summary or opportunity.last_summary or ""
        return HubSpotExportPreview(
            workflow_run_id=run.id,
            deal=HubSpotDealPreview(
                properties={
                    "dealname": opportunity.opportunity_name,
                    "amount": str(opportunity.amount),
                    "pipeline": "default",
                    "dealstage": STAGE_TO_HUBSPOT.get(opportunity.stage, "appointmentscheduled"),
                    "description": description,
                    "hubspot_owner_id": owner_id,
                }
            ),
            note=HubSpotNotePreview(body=self._build_note_body(run, opportunity, changes)),
            tasks=[
                HubSpotTaskPreview(
                    local_task_id=task.id,
                    subject=task.approved_title or task.title,
                    body=task.approved_description or task.description,
                    due_label=task.approved_due_label or task.due_label,
                    owner_id=owner_id,
                )
                for task in tasks
            ],
        )

    def _get_completed_run_context(
        self,
        session: Session,
        run_id: str,
    ) -> tuple[WorkflowRun, Opportunity]:
        run = session.get(WorkflowRun, run_id)
        if run is None:
            raise LookupError("Workflow run not found.")
        if run.status != "completed":
            raise ValueError("HubSpot export is only available for completed runs.")
        opportunity = session.get(Opportunity, run.opportunity_id)
        if opportunity is None:
            raise LookupError("Opportunity not found.")
        return run, opportunity

    @staticmethod
    def _build_note_body(
        run: WorkflowRun,
        opportunity: Opportunity,
        changes: list[ProposedChange],
    ) -> str:
        lines = [
            f"Workflow run: {run.id}",
            f"Opportunity: {opportunity.opportunity_name}",
            f"Account: {opportunity.account_name}",
            "",
            "Summary:",
            run.summary or opportunity.last_summary or "No summary captured.",
            "",
            "Approved CRM changes:",
        ]
        if not changes:
            lines.append("- None")
        for change in changes:
            final_value = change.edited_value or change.proposed_value
            lines.append(
                "- "
                f"{change.label}: {change.current_value} -> {final_value} "
                f"(proposed: {change.proposed_value}; evidence: {change.evidence_snippet})"
            )
        lines.extend(["", "Email export: local only"])
        return "\n".join(lines)

    @staticmethod
    def _result_from_record(record: HubSpotExport) -> HubSpotExportResult:
        deal = (
            HubSpotObjectResult(id=record.deal_id, url=record.deal_url)
            if record.deal_id and record.deal_url
            else None
        )
        note = (
            HubSpotObjectResult(id=record.note_id, url=record.note_url)
            if record.note_id and record.note_url
            else None
        )
        return HubSpotExportResult(
            workflow_run_id=record.workflow_run_id,
            status=record.status,  # type: ignore[arg-type]
            deal=deal,
            note=note,
            tasks=[HubSpotTaskResult.model_validate(item) for item in record.task_results],
            error_message=record.error_message,
            exported_at=record.exported_at,
        )

    @staticmethod
    def _build_client(settings: Settings) -> HubSpotClient | None:
        token: SecretStr | None = settings.hubspot_access_token
        if token is None or not token.get_secret_value().strip():
            return None
        return HubSpotClient(
            access_token=token.get_secret_value(),
            base_url=settings.hubspot_base_url,
        )
