from __future__ import annotations

from typing import Any

import pytest
from sqlmodel import select

from backend.adapters.hubspot import HubSpotClientError
from backend.core.config import Settings
from backend.models import FollowUpTask, HubSpotExport


def _build_approval_payload(run_detail: dict[str, Any]) -> dict[str, Any]:
    review = run_detail["review_package"]
    return {
        "decision": "approve",
        "reviewer_name": "Export QA",
        "changes": [
            {"id": item["id"], "approved": True, "edited_value": item["proposed_value"]}
            for item in review["proposed_changes"]
        ],
        "tasks": [
            {
                "id": item["id"],
                "approved": True,
                "edited_title": f"Approved: {item['title']}",
                "edited_description": f"Approved body: {item['description']}",
                "edited_due_label": "Next Tuesday",
            }
            for item in review["tasks"]
        ],
        "email": {"approved": True},
    }


def _create_completed_run(client) -> dict[str, Any]:
    create_response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": "opp_acme_q3_expand",
            "transcript": (
                "Dana Ruiz confirmed budget is approved for the Q3 expansion. "
                "The opportunity is now in Proposal and the next step is to send "
                "a security review recap by next Tuesday."
            ),
        },
    )
    assert create_response.status_code == 201
    run_detail = create_response.json()

    approve_response = client.post(
        f"/api/workflows/runs/{run_detail['id']}/approve",
        json=_build_approval_payload(run_detail),
    )
    assert approve_response.status_code == 200
    return approve_response.json()


@pytest.fixture
def hubspot_settings(settings: Settings) -> Settings:
    data = settings.model_dump()
    data.update(
        {
            "hubspot_access_token": "test-token",
            "hubspot_owner_id": "owner-123",
            "hubspot_base_url": "https://hubapi.test",
        }
    )
    return Settings(**data)


class FakeHubSpotClient:
    def __init__(self) -> None:
        self.created_deals: list[dict[str, Any]] = []
        self.created_notes: list[dict[str, Any]] = []
        self.created_tasks: list[dict[str, Any]] = []

    def create_deal(self, properties: dict[str, str]) -> dict[str, str]:
        self.created_deals.append(properties)
        return {"id": "deal-1", "url": "https://app.hubspot.test/deal-1"}

    def create_note(self, *, deal_id: str, body: str) -> dict[str, str]:
        self.created_notes.append({"deal_id": deal_id, "body": body})
        return {"id": "note-1", "url": "https://app.hubspot.test/note-1"}

    def create_task(
        self,
        *,
        deal_id: str,
        subject: str,
        body: str,
        due_label: str,
        owner_id: str,
    ) -> dict[str, str]:
        task_id = f"task-{len(self.created_tasks) + 1}"
        self.created_tasks.append(
            {
                "deal_id": deal_id,
                "subject": subject,
                "body": body,
                "due_label": due_label,
                "owner_id": owner_id,
            }
        )
        return {"id": task_id, "url": f"https://app.hubspot.test/{task_id}"}


class FailingSecondTaskHubSpotClient(FakeHubSpotClient):
    def __init__(self) -> None:
        super().__init__()
        self.failed_once = False

    def create_deal(self, properties: dict[str, str]) -> dict[str, str]:
        deal_id = f"deal-{len(self.created_deals) + 1}"
        self.created_deals.append(properties)
        return {"id": deal_id, "url": f"https://app.hubspot.test/{deal_id}"}

    def create_note(self, *, deal_id: str, body: str) -> dict[str, str]:
        note_id = f"note-{len(self.created_notes) + 1}"
        self.created_notes.append({"deal_id": deal_id, "body": body})
        return {"id": note_id, "url": f"https://app.hubspot.test/{note_id}"}

    def create_task(
        self,
        *,
        deal_id: str,
        subject: str,
        body: str,
        due_label: str,
        owner_id: str,
    ) -> dict[str, str]:
        if len(self.created_tasks) == 1 and not self.failed_once:
            self.failed_once = True
            raise HubSpotClientError("temporary task failure")
        return super().create_task(
            deal_id=deal_id,
            subject=subject,
            body=body,
            due_label=due_label,
            owner_id=owner_id,
        )


def test_hubspot_export_preview_requires_completed_run(client) -> None:
    create_response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": "opp_acme_q3_expand",
            "transcript": "Budget is approved and the next step is a proposal.",
        },
    )
    run_detail = create_response.json()

    preview_response = client.get(
        f"/api/workflows/runs/{run_detail['id']}/hubspot-export/preview"
    )

    assert preview_response.status_code == 400
    assert preview_response.json()["detail"] == "HubSpot export is only available for completed runs."


def test_hubspot_export_preview_returns_deal_note_and_approved_tasks(client) -> None:
    completed = _create_completed_run(client)

    preview_response = client.get(f"/api/workflows/runs/{completed['id']}/hubspot-export/preview")

    assert preview_response.status_code == 200
    preview = preview_response.json()
    assert preview["workflow_run_id"] == completed["id"]
    assert preview["deal"]["properties"]["pipeline"] == "default"
    assert preview["deal"]["properties"]["dealstage"] == "decisionmakerboughtin"
    assert preview["deal"]["properties"]["hubspot_owner_id"] == ""
    assert "Email export: local only" in preview["note"]["body"]
    assert "Dana Ruiz" in preview["note"]["body"]
    assert preview["tasks"]
    assert all(task["subject"].startswith("Approved: ") for task in preview["tasks"])


def test_hubspot_export_requires_private_app_configuration(client) -> None:
    completed = _create_completed_run(client)

    export_response = client.post(f"/api/workflows/runs/{completed['id']}/hubspot-export")

    assert export_response.status_code == 503
    assert export_response.json()["detail"] == "HubSpot export is not configured."


def test_hubspot_export_creates_records_once_and_returns_persisted_result(
    hubspot_settings: Settings,
) -> None:
    from fastapi.testclient import TestClient

    from backend.main import create_app

    app = create_app(hubspot_settings)
    fake_client = FakeHubSpotClient()
    app.state.container.hubspot_export_service.hubspot_client = fake_client

    with TestClient(app) as client:
        completed = _create_completed_run(client)

        first_response = client.post(f"/api/workflows/runs/{completed['id']}/hubspot-export")
        second_response = client.post(f"/api/workflows/runs/{completed['id']}/hubspot-export")

    assert first_response.status_code == 200
    assert second_response.status_code == 200
    first = first_response.json()
    second = second_response.json()
    assert first == second
    assert first["status"] == "succeeded"
    assert first["deal"]["id"] == "deal-1"
    assert first["note"]["id"] == "note-1"
    assert len(first["tasks"]) == len(fake_client.created_tasks)
    assert len(fake_client.created_deals) == 1
    assert len(fake_client.created_notes) == 1


def test_hubspot_export_retry_reuses_partial_deal_and_task_results(
    hubspot_settings: Settings,
) -> None:
    from fastapi.testclient import TestClient

    from backend.main import create_app

    app = create_app(hubspot_settings)
    fake_client = FailingSecondTaskHubSpotClient()
    app.state.container.hubspot_export_service.hubspot_client = fake_client

    with TestClient(app) as client:
        completed = _create_completed_run(client)
        with app.state.container.session_factory() as session:
            session.add(
                FollowUpTask(
                    id=f"task_extra_{completed['id']}",
                    workflow_run_id=completed["id"],
                    opportunity_id=completed["opportunity"]["id"],
                    title="Schedule implementation review",
                    description="Confirm implementation owners and review timeline.",
                    due_label="tomorrow",
                    owner_name="Dana Ruiz",
                    approved_title="Approved: Schedule implementation review",
                    approved_description="Approved body: Confirm implementation owners.",
                    approved_due_label="tomorrow",
                    status="approved",
                )
            )
            session.commit()
        expected_task_count = len(
            client.get(f"/api/workflows/runs/{completed['id']}/hubspot-export/preview").json()[
                "tasks"
            ]
        )

        first_response = client.post(f"/api/workflows/runs/{completed['id']}/hubspot-export")
        assert first_response.status_code == 502
        with app.state.container.session_factory() as session:
            partial = session.exec(
                select(HubSpotExport).where(HubSpotExport.workflow_run_id == completed["id"])
            ).one()
            assert partial.status == "failed"
            assert partial.deal_id == "deal-1"
            assert len(partial.task_results) == 1

        second_response = client.post(f"/api/workflows/runs/{completed['id']}/hubspot-export")

    assert second_response.status_code == 200
    second = second_response.json()
    assert second["status"] == "succeeded"
    assert second["deal"]["id"] == "deal-1"
    assert len(second["tasks"]) == expected_task_count
    assert len(fake_client.created_deals) == 1
    assert len(fake_client.created_tasks) == expected_task_count
