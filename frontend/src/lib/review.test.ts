import { describe, expect, it } from "vitest";

import { buildApprovalPayload, createInitialReviewState, selectedCounts } from "./review";
import { WorkflowRunDetail } from "./types";

const runDetail: WorkflowRunDetail = {
  id: "run_123",
  opportunity: {
    id: "opp_1",
    account_name: "Acme Logistics",
    opportunity_name: "Expansion",
    owner_name: "Jordan",
    stage: "Discovery",
    amount: 100000,
    budget_status: "Unknown",
    timeline_status: "Unknown",
    decision_maker: "Unknown",
    next_step: "Unknown",
    risk_level: "Medium",
    competitor: "None",
    last_summary: "Summary",
  },
  status: "awaiting_approval",
  transcript: "Transcript",
  validation_flags: [],
  proposed_changes: [],
  tasks: [],
  audit_entries: [],
  created_at: "2026-03-12T00:00:00Z",
  updated_at: "2026-03-12T00:00:00Z",
  review_package: {
    summary: "A review summary",
    validation_flags: [],
    extracted_facts: {
      meeting_outcome: "Clear follow-up identified",
      customer_goals: [],
      pain_points: [],
      budget_status: { value: "Confirmed", evidence: "", confidence: 0.9, rationale: "" },
      timeline: { value: "Q3", evidence: "", confidence: 0.7, rationale: "" },
      decision_maker: { value: "Dana Ruiz", evidence: "", confidence: 0.8, rationale: "" },
      next_step: { value: "Send proposal", evidence: "", confidence: 0.8, rationale: "" },
      next_step_due: { value: "by next Tuesday", evidence: "", confidence: 0.7, rationale: "" },
      risk_level: { value: "Low", evidence: "", confidence: 0.7, rationale: "" },
      competitor: { value: "None", evidence: "", confidence: 0.5, rationale: "" },
      stage_signal: { value: "Proposal", evidence: "", confidence: 0.7, rationale: "" },
      sentiment: "positive",
      open_questions: [],
    },
    proposed_changes: [
      {
        id: "chg_1",
        field_name: "budget_status",
        label: "Budget Status",
        current_value: "Unknown",
        proposed_value: "Confirmed",
        confidence: 0.9,
        evidence_snippet: "Budget is approved.",
        rationale: "Clear budget confirmation.",
        status: "pending",
      },
    ],
    tasks: [
      {
        id: "tsk_1",
        title: "Send proposal",
        description: "Deliver proposal by Tuesday.",
        due_label: "by next Tuesday",
        owner_name: "Jordan",
        rationale: "Explicit next step.",
        evidence_snippet: "Next step is for us to send the proposal.",
        confidence: 0.8,
        status: "pending",
      },
    ],
    email_draft: {
      id: "eml_1",
      subject: "Next steps for Acme Logistics",
      body: "Hi team,\n\nThanks again.",
      rationale: "Follow-up email draft",
      status: "pending",
    },
  },
};

describe("review helpers", () => {
  it("creates editable review state from a run payload", () => {
    const state = createInitialReviewState(runDetail);

    expect(state.changes.chg_1.editedValue).toBe("Confirmed");
    expect(state.tasks.tsk_1.editedTitle).toBe("Send proposal");
    expect(state.email.approved).toBe(true);
  });

  it("builds approval payloads from edited state", () => {
    const state = createInitialReviewState(runDetail);
    state.changes.chg_1.editedValue = "Approved";
    state.tasks.tsk_1.approved = false;

    const payload = buildApprovalPayload(runDetail, state, "approve");

    expect(payload.changes[0].edited_value).toBe("Approved");
    expect(payload.tasks[0].approved).toBe(false);
    expect(payload.email.approved).toBe(true);
  });

  it("counts selected items for the approval scope summary", () => {
    const state = createInitialReviewState(runDetail);
    state.tasks.tsk_1.approved = false;

    expect(selectedCounts(state)).toEqual({
      approvedChanges: 1,
      approvedTasks: 0,
      emailApproved: true,
    });
  });
});
