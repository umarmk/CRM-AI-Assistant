from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.api.deps import get_container
from backend.core.container import AppContainer
from backend.schemas.api import HealthResponse

router = APIRouter(prefix="/api/health", tags=["health"])


# Expose a minimal readiness endpoint for the frontend and local diagnostics.
@router.get("", response_model=HealthResponse)
def health_check(container: AppContainer = Depends(get_container)) -> HealthResponse:
    return HealthResponse(environment=container.settings.app_env)
