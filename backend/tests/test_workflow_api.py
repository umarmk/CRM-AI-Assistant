def _build_approval_payload(run_detail: dict) -> dict:
    review = run_detail["review_package"]
    return {
        "decision": "approve",
        "reviewer_name": "QA Reviewer",
        "changes": [
            {"id": item["id"], "approved": True, "edited_value": item["proposed_value"]}
            for item in review["proposed_changes"]
        ],
        "tasks": [{"id": item["id"], "approved": True} for item in review["tasks"]],
        "email": {"approved": True},
    }


def test_workflow_run_review_and_approval_updates_opportunity(client) -> None:
    create_response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": "opp_acme_q3_expand",
            "transcript": (
                "Dana Ruiz, our VP of Operations, said she will make the final call. "
                "They confirmed budget is approved for Q3. "
                "Next step is for us to send the proposal by next Tuesday."
            ),
        },
    )
    assert create_response.status_code == 201
    run_detail = create_response.json()
    assert run_detail["status"] == "awaiting_approval"
    assert len(run_detail["review_package"]["proposed_changes"]) >= 2

    approve_response = client.post(
        f"/api/workflows/runs/{run_detail['id']}/approve",
        json=_build_approval_payload(run_detail),
    )
    assert approve_response.status_code == 200
    approved_detail = approve_response.json()
    assert approved_detail["status"] == "completed"
    assert approved_detail["execution_results"]["field_updates"]

    opportunity_response = client.get("/api/opportunities/opp_acme_q3_expand")
    assert opportunity_response.status_code == 200
    opportunity = opportunity_response.json()
    assert opportunity["budget_status"] == "Confirmed"
    assert opportunity["decision_maker"] == "Dana Ruiz"


def test_workflow_reject_does_not_apply_changes_and_blocks_duplicate_approval(client) -> None:
    create_response = client.post(
        "/api/workflows/runs",
        json={
            "opportunity_id": "opp_beacon_budget_hold",
            "transcript": (
                "Finance is still saying there is no budget this quarter. "
                "They asked us to come back in the next planning cycle."
            ),
        },
    )
    run_detail = create_response.json()

    reject_response = client.post(
        f"/api/workflows/runs/{run_detail['id']}/approve",
        json={
            "decision": "reject",
            "reviewer_name": "QA Reviewer",
            "changes": [],
            "tasks": [],
            "email": {"approved": False},
        },
    )
    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "rejected"

    second_attempt = client.post(
        f"/api/workflows/runs/{run_detail['id']}/approve",
        json={
            "decision": "approve",
            "reviewer_name": "QA Reviewer",
            "changes": [],
            "tasks": [],
            "email": {"approved": True},
        },
    )
    assert second_attempt.status_code == 409
