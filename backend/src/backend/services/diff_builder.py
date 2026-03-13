from __future__ import annotations

from uuid import uuid4

from backend.models import Opportunity
from backend.schemas.api import ExtractedFacts, FactValue, ProposedChangeItem

STAGE_ORDER = {
    "Qualification": 0,
    "Discovery": 1,
    "Evaluation": 2,
    "Proposal": 3,
    "Negotiation": 4,
    "Closed Won": 5,
    "Closed Lost": 5,
}


# Normalize free-form values before comparing CRM state with extracted facts.
def _normalize(value: str | None) -> str:
    return (value or "").strip().lower()


# Treat empty, unknown, or non-answers as not actionable for CRM updates.
def _is_unknown(fact: FactValue) -> bool:
    return _normalize(fact.value) in {"", "unknown", "none", "not discussed"}


# Convert a confident fact into a reviewable CRM field change when values differ.
def _make_change(
    *,
    field_name: str,
    label: str,
    current_value: str | None,
    fact: FactValue,
) -> ProposedChangeItem | None:
    if _is_unknown(fact) or fact.confidence < 0.55:
        return None
    if _normalize(current_value) == _normalize(fact.value):
        return None
    return ProposedChangeItem(
        id=f"chg_{uuid4().hex[:12]}",
        field_name=field_name,
        label=label,
        current_value=current_value or "Unknown",
        proposed_value=fact.value.strip(),
        confidence=fact.confidence,
        evidence_snippet=fact.evidence,
        rationale=fact.rationale or f"Transcript supports updating {label.lower()}.",
    )


# Build the list of reviewer-approved CRM changes suggested by the transcript.
def build_change_proposals(opportunity: Opportunity, facts: ExtractedFacts) -> list[ProposedChangeItem]:
    changes: list[ProposedChangeItem] = []

    field_specs = [
        ("budget_status", "Budget Status", opportunity.budget_status, facts.budget_status),
        ("timeline_status", "Timeline", opportunity.timeline_status, facts.timeline),
        ("decision_maker", "Decision Maker", opportunity.decision_maker, facts.decision_maker),
        ("next_step", "Next Step", opportunity.next_step, facts.next_step),
        ("risk_level", "Risk Level", opportunity.risk_level, facts.risk_level),
        ("competitor", "Competitor", opportunity.competitor, facts.competitor),
    ]

    for field_name, label, current_value, fact in field_specs:
        candidate = _make_change(
            field_name=field_name,
            label=label,
            current_value=current_value,
            fact=fact,
        )
        if candidate is not None:
            changes.append(candidate)

    # Only move stages forward to avoid regressing the opportunity accidentally.
    stage_fact = facts.stage_signal
    if not _is_unknown(stage_fact) and stage_fact.confidence >= 0.6:
        current_stage_rank = STAGE_ORDER.get(opportunity.stage, 0)
        proposed_stage_rank = STAGE_ORDER.get(stage_fact.value, current_stage_rank)
        if proposed_stage_rank >= current_stage_rank and _normalize(opportunity.stage) != _normalize(
            stage_fact.value
        ):
            changes.append(
                ProposedChangeItem(
                    id=f"chg_{uuid4().hex[:12]}",
                    field_name="stage",
                    label="Stage",
                    current_value=opportunity.stage,
                    proposed_value=stage_fact.value,
                    confidence=stage_fact.confidence,
                    evidence_snippet=stage_fact.evidence,
                    rationale=stage_fact.rationale or "Transcript suggests the opportunity has advanced.",
                )
            )

    return changes
