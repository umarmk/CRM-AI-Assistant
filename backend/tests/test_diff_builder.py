from backend.models import Opportunity
from backend.schemas.api import ExtractedFacts, FactValue
from backend.services.diff_builder import build_change_proposals


def test_build_change_proposals_skips_unchanged_and_unknown_values() -> None:
    opportunity = Opportunity(
        id="opp_test",
        account_name="Example",
        opportunity_name="Example Deal",
        owner_name="Taylor",
        budget_status="Confirmed",
        timeline_status="Q3",
        decision_maker="Dana Ruiz",
        next_step="Send proposal",
        risk_level="Medium",
        competitor="None",
    )
    facts = ExtractedFacts(
        budget_status=FactValue(value="Confirmed", confidence=0.9, evidence="Budget is approved."),
        timeline=FactValue(value="unknown"),
        decision_maker=FactValue(value="Dana Ruiz", confidence=0.9, evidence="Dana Ruiz will decide."),
        next_step=FactValue(value="unknown"),
        risk_level=FactValue(value="High", confidence=0.7, evidence="There is a blocker."),
        competitor=FactValue(value="ServiceBoard", confidence=0.8, evidence="They mentioned ServiceBoard."),
        stage_signal=FactValue(value="Discovery", confidence=0.9, evidence="Still discovering."),
    )

    changes = build_change_proposals(opportunity, facts)
    changed_fields = {change.field_name for change in changes}

    assert changed_fields == {"risk_level", "competitor"}


def test_build_change_proposals_allows_forward_stage_progression_only() -> None:
    opportunity = Opportunity(
        id="opp_test_2",
        account_name="Example",
        opportunity_name="Example Deal",
        owner_name="Taylor",
        stage="Evaluation",
    )
    facts = ExtractedFacts(
        stage_signal=FactValue(
            value="Negotiation",
            confidence=0.8,
            evidence="The deal is in procurement now.",
            rationale="The transcript explicitly references procurement.",
        )
    )

    changes = build_change_proposals(opportunity, facts)

    assert any(change.field_name == "stage" for change in changes)
