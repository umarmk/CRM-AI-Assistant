import {
  OpportunityDetail,
  OpportunitySummary,
  HubSpotExportPreview,
  HubSpotExportResult,
  RunCreatePayload,
  TranscriptScenario,
  WorkflowRunDetail,
  WorkflowRunSummary,
} from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

// Shared fetch wrapper that centralizes API base URL, headers, and error handling.
async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    cache: "no-store",
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let detail = response.statusText;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) {
        detail = payload.detail;
      }
    } catch {
      // Ignore JSON parsing failures and use the HTTP status text.
    }
    throw new Error(detail);
  }

  return (await response.json()) as T;
}

// Load the opportunity list for the landing page.
export function listOpportunities() {
  return apiFetch<OpportunitySummary[]>("/api/opportunities");
}

// Load the detail view for a single opportunity.
export function getOpportunity(opportunityId: string) {
  return apiFetch<OpportunityDetail>(`/api/opportunities/${opportunityId}`);
}

// Load seeded demo transcripts that can be dropped into the input workflow.
export function listTranscriptScenarios() {
  return apiFetch<TranscriptScenario[]>("/api/sample-transcripts");
}

// Load workflow history for the run history screen.
export function listRuns() {
  return apiFetch<WorkflowRunSummary[]>("/api/workflows/runs");
}

// Load the full review package for one workflow run.
export function getRun(runId: string) {
  return apiFetch<WorkflowRunDetail>(`/api/workflows/runs/${runId}`);
}

// Start a new backend workflow from the submitted transcript payload.
export function createRun(payload: RunCreatePayload) {
  return apiFetch<WorkflowRunDetail>("/api/workflows/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// Send the reviewer's approval or rejection payload back to the backend.
export function approveRun(runId: string, payload: Record<string, unknown>) {
  return apiFetch<WorkflowRunDetail>(`/api/workflows/runs/${runId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

// Load HubSpot export payload before the reviewer confirms external writes.
export function previewHubSpotExport(runId: string) {
  return apiFetch<HubSpotExportPreview>(`/api/workflows/runs/${runId}/hubspot-export/preview`);
}

// Execute the confirmed HubSpot export for a completed workflow run.
export function exportRunToHubSpot(runId: string) {
  return apiFetch<HubSpotExportResult>(`/api/workflows/runs/${runId}/hubspot-export`, {
    method: "POST",
  });
}
