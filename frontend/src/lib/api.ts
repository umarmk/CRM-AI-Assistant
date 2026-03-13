import {
  OpportunityDetail,
  OpportunitySummary,
  RunCreatePayload,
  TranscriptScenario,
  WorkflowRunDetail,
  WorkflowRunSummary,
} from "@/lib/types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://127.0.0.1:8000";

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

export function listOpportunities() {
  return apiFetch<OpportunitySummary[]>("/api/opportunities");
}

export function getOpportunity(opportunityId: string) {
  return apiFetch<OpportunityDetail>(`/api/opportunities/${opportunityId}`);
}

export function listTranscriptScenarios() {
  return apiFetch<TranscriptScenario[]>("/api/sample-transcripts");
}

export function listRuns() {
  return apiFetch<WorkflowRunSummary[]>("/api/workflows/runs");
}

export function getRun(runId: string) {
  return apiFetch<WorkflowRunDetail>(`/api/workflows/runs/${runId}`);
}

export function createRun(payload: RunCreatePayload) {
  return apiFetch<WorkflowRunDetail>("/api/workflows/runs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function approveRun(runId: string, payload: Record<string, unknown>) {
  return apiFetch<WorkflowRunDetail>(`/api/workflows/runs/${runId}/approve`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
