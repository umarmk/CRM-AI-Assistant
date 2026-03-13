from __future__ import annotations

from fastapi import Depends, HTTPException, Request

from backend.core.container import AppContainer
from backend.services.rate_limit import RateLimitExceededError


def get_container(request: Request) -> AppContainer:
    return request.app.state.container


def get_session(container: AppContainer = Depends(get_container)):
    with container.session_factory() as session:
        yield session


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def enforce_write_rate_limit(
    request: Request,
    container: AppContainer = Depends(get_container),
) -> None:
    try:
        container.rate_limiter.check("workflow_write", _client_key(request))
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
