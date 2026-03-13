from __future__ import annotations

from uuid import uuid4

from sqlmodel import Session

from backend.models import AuditLog


class AuditAdapter:
    def record(self, session: Session, workflow_run_id: str, event_type: str, *, actor: str, payload: dict) -> None:
        session.add(
            AuditLog(
                id=f"aud_{uuid4().hex[:12]}",
                workflow_run_id=workflow_run_id,
                actor=actor,
                event_type=event_type,
                payload=payload,
            )
        )
