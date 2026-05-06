from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.deps import enforce_write_rate_limit, get_container
from backend.core.container import AppContainer
from backend.schemas.api import (
    HubSpotExportPreview,
    HubSpotExportResult,
    RunApprovalRequest,
    RunCreateRequest,
    WorkflowRunDetail,
    WorkflowRunSummary,
)
from backend.services.hubspot_export import HubSpotExportNotConfigured

router = APIRouter(prefix="/api/workflows", tags=["workflow"])


# List previously created workflow runs for the history screen.
@router.get("/runs", response_model=list[WorkflowRunSummary])
def list_runs(container: AppContainer = Depends(get_container)) -> list[WorkflowRunSummary]:
    return container.workflow_runner.list_runs()


# Return the full review package and audit trail for a single run.
@router.get("/runs/{run_id}", response_model=WorkflowRunDetail)
def get_run(run_id: str, container: AppContainer = Depends(get_container)) -> WorkflowRunDetail:
    try:
        return container.workflow_runner.get_run_detail(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# Start a new transcript-to-review workflow run.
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


# Resume a paused workflow with the human reviewer's decision payload.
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


@router.get(
    "/runs/{run_id}/hubspot-export/preview",
    response_model=HubSpotExportPreview,
)
def preview_hubspot_export(
    run_id: str,
    container: AppContainer = Depends(get_container),
) -> HubSpotExportPreview:
    try:
        return container.hubspot_export_service.preview(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/runs/{run_id}/hubspot-export",
    response_model=HubSpotExportResult,
    dependencies=[Depends(enforce_write_rate_limit)],
)
def export_to_hubspot(
    run_id: str,
    container: AppContainer = Depends(get_container),
) -> HubSpotExportResult:
    try:
        result = container.hubspot_export_service.export(run_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HubSpotExportNotConfigured as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if result.status == "failed":
        raise HTTPException(status_code=502, detail=result.error_message or "HubSpot export failed.")
    return result
