from __future__ import annotations

from typing import Any

from backend.sample_data.transcripts import TRANSCRIPT_SCENARIOS


def _scenario_by_id(scenario_id: str) -> dict[str, Any]:
    return next(item for item in TRANSCRIPT_SCENARIOS if item["id"] == scenario_id)


def test_golden_scenario_acme_budget_confirmed(client) -> None:
    scenario = _scenario_by_id("scenario_acme_budget_confirmed")

    response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": scenario["opportunity_id"],
            "transcript": scenario["transcript"],
        },
    )

    assert response.status_code == 201
    review = response.json()["review_package"]

    assert review["extracted_facts"]["decision_maker"]["value"] == "Dana Ruiz"
    assert any(
        change["field_name"] == "budget_status" and change["proposed_value"] == "Confirmed"
        for change in review["proposed_changes"]
    )
    assert any("proposal" in task["title"].lower() for task in review["tasks"])


def test_golden_scenario_evergreen_avoids_guessed_updates(client) -> None:
    scenario = _scenario_by_id("scenario_evergreen_no_update")

    response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": scenario["opportunity_id"],
            "transcript": scenario["transcript"],
        },
    )

    assert response.status_code == 201
    review = response.json()["review_package"]

    assert review["proposed_changes"] == []
    assert "Low-information transcript" in review["validation_flags"][0]
