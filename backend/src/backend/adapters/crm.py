from __future__ import annotations

from sqlmodel import Session, select

from backend.models import Opportunity, ProposedChange

ALLOWED_FIELDS = {
    "budget_status",
    "timeline_status",
    "decision_maker",
    "next_step",
    "risk_level",
    "competitor",
    "stage",
}


class DemoCRMAdapter:
    def list_opportunities(self, session: Session) -> list[Opportunity]:
        return list(session.exec(select(Opportunity).order_by(Opportunity.account_name)))

    def get_opportunity(self, session: Session, opportunity_id: str) -> Opportunity | None:
        return session.get(Opportunity, opportunity_id)

    def apply_change(
        self,
        opportunity: Opportunity,
        change: ProposedChange,
        final_value: str,
    ) -> dict[str, str]:
        if change.field_name not in ALLOWED_FIELDS:
            raise ValueError(f"Unsupported CRM field: {change.field_name}")

        before = getattr(opportunity, change.field_name)
        if before == final_value:
            return {
                "change_id": change.id,
                "field_name": change.field_name,
                "status": "skipped",
                "before": before,
                "after": final_value,
            }

        setattr(opportunity, change.field_name, final_value)
        return {
            "change_id": change.id,
            "field_name": change.field_name,
            "status": "applied",
            "before": before,
            "after": final_value,
        }
