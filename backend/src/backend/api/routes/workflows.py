from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.deps import enforce_write_rate_limit, get_container
from backend.core.container import AppContainer
from backend.schemas.api import (
    RunApprovalRequest,
    RunCreateRequest,
    WorkflowRunDetail,
    WorkflowRunSummary,
)

router = APIRouter(prefix="/api/workflows", tags=["workflow"])


@router.get("/runs", response_model=list[WorkflowRunSummary])
def list_runs(container: AppContainer = Depends(get_container)) -> list[WorkflowRunSummary]:
    return container.workflow_runner.list_runs()


@router.get("/runs/{run_id}", response_model=WorkflowRunDetail)
def get_run(run_id: str, container: AppContainer = Depends(get_container)) -> WorkflowRunDetail:
    try:
        return container.workflow_runner.get_run_detail(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/runs",
    response_model=WorkflowRunDetail,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(enforce_write_rate_limit)],
)
def create_run(
    payload: RunCreateRequest,
    container: AppContainer = Depends(get_container),
) -> WorkflowRunDetail:
    try:
        return container.workflow_runner.start_run(payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post(
    "/runs/{run_id}/approve",
    response_model=WorkflowRunDetail,
    dependencies=[Depends(enforce_write_rate_limit)],
)
def approve_run(
    run_id: str,
    payload: RunApprovalRequest,
    container: AppContainer = Depends(get_container),
) -> WorkflowRunDetail:
    try:
        return container.workflow_runner.approve_run(run_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
