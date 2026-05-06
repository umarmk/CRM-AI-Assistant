from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import sessionmaker
from sqlmodel import Session

from backend.core.config import Settings
from backend.services.hubspot_export import HubSpotExportService
from backend.services.rate_limit import SimpleRateLimiter
from backend.workflows.graph import WorkflowRunner


# Lightweight dependency container attached to FastAPI app state.
@dataclass(slots=True)
class AppContainer:
    settings: Settings
    session_factory: sessionmaker[Session]
    workflow_runner: WorkflowRunner
    hubspot_export_service: HubSpotExportService
    rate_limiter: SimpleRateLimiter
