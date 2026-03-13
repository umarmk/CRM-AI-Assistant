from __future__ import annotations

from sqlmodel import Session, select

from backend.models import Opportunity
from backend.sample_data.opportunities import seeded_opportunities


def seed_demo_data(session: Session) -> None:
    existing = session.exec(select(Opportunity.id)).first()
    if existing:
        return

    for payload in seeded_opportunities():
        session.add(Opportunity.model_validate(payload))
    session.commit()
