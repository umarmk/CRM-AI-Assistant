from __future__ import annotations

from fastapi import Depends, HTTPException, Request

from backend.core.container import AppContainer
from backend.services.rate_limit import RateLimitExceededError


# Pull the shared application container off the current FastAPI app instance.
def get_container(request: Request) -> AppContainer:
    return request.app.state.container


# Open a short-lived database session for the lifetime of each request.
def get_session(container: AppContainer = Depends(get_container)):
    with container.session_factory() as session:
        yield session


# Use the client IP as the rate-limit key for write-heavy workflow endpoints.
def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# Reject create/approve requests once the per-client write budget is exhausted.
def enforce_write_rate_limit(
    request: Request,
    container: AppContainer = Depends(get_container),
) -> None:
    try:
        container.rate_limiter.check("workflow_write", _client_key(request))
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
