from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from backend.adapters.crm import DemoCRMAdapter
from backend.api.deps import get_session
from backend.schemas.api import OpportunityDetail, OpportunitySummary, TranscriptScenarioResponse
from backend.services.presentation import (
    serialize_opportunity,
    serialize_opportunity_detail,
    serialize_scenarios,
)

router = APIRouter(tags=["opportunities"])
crm_adapter = DemoCRMAdapter()


# Return the seeded CRM opportunities shown on the frontend landing page.
@router.get("/api/opportunities", response_model=list[OpportunitySummary])
def list_opportunities(session=Depends(get_session)) -> list[OpportunitySummary]:
    return [serialize_opportunity(item) for item in crm_adapter.list_opportunities(session)]


# Load the current CRM snapshot for a single opportunity.
@router.get("/api/opportunities/{opportunity_id}", response_model=OpportunityDetail)
def get_opportunity(opportunity_id: str, session=Depends(get_session)) -> OpportunityDetail:
    opportunity = crm_adapter.get_opportunity(session, opportunity_id)
    if opportunity is None:
        raise HTTPException(status_code=404, detail="Opportunity not found.")
    return serialize_opportunity_detail(opportunity)


# Serve curated sample transcripts that help demo the review workflow.
@router.get("/api/sample-transcripts", response_model=list[TranscriptScenarioResponse])
def list_sample_transcripts() -> list[TranscriptScenarioResponse]:
    return serialize_scenarios()
