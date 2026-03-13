import { WorkflowRunDetail } from "@/lib/types";

// Local editable review state that mirrors the approval controls in the UI.
export interface ReviewState {
  changes: Record<string, { approved: boolean; editedValue: string }>;
  tasks: Record<
    string,
    {
      approved: boolean;
      editedTitle: string;
      editedDescription: string;
      editedDueLabel: string;
    }
  >;
  email: {
    approved: boolean;
    subject: string;
    body: string;
  };
}

// Seed the review form state from the workflow package returned by the backend.
export function createInitialReviewState(run: WorkflowRunDetail): ReviewState {
  return {
    changes: Object.fromEntries(
      (run.review_package?.proposed_changes ?? []).map((item) => [
        item.id,
        {
          approved: true,
          editedValue: item.proposed_value,
        },
      ]),
    ),
    tasks: Object.fromEntries(
      (run.review_package?.tasks ?? []).map((item) => [
        item.id,
        {
          approved: true,
          editedTitle: item.title,
          editedDescription: item.description,
          editedDueLabel: item.due_label,
        },
      ]),
    ),
    email: {
      approved: true,
      subject: run.review_package?.email_draft.subject ?? "",
      body: run.review_package?.email_draft.body ?? "",
    },
  };
}

// Build the backend approval payload from the current reviewer edits and toggles.
export function buildApprovalPayload(
  run: WorkflowRunDetail,
  state: ReviewState,
  decision: "approve" | "reject",
) {
  const review = run.review_package;
  return {
    decision,
    reviewer_name: "Demo Reviewer",
    changes: (review?.proposed_changes ?? []).map((item) => ({
      id: item.id,
      approved: decision === "approve" ? state.changes[item.id]?.approved ?? true : false,
      edited_value: state.changes[item.id]?.editedValue ?? item.proposed_value,
    })),
    tasks: (review?.tasks ?? []).map((item) => ({
      id: item.id,
      approved: decision === "approve" ? state.tasks[item.id]?.approved ?? true : false,
      edited_title: state.tasks[item.id]?.editedTitle ?? item.title,
      edited_description: state.tasks[item.id]?.editedDescription ?? item.description,
      edited_due_label: state.tasks[item.id]?.editedDueLabel ?? item.due_label,
    })),
    email: {
      approved: decision === "approve" ? state.email.approved : false,
      subject: state.email.subject,
      body: state.email.body,
    },
  };
}

// Summarize how many items are currently selected for approval.
export function selectedCounts(state: ReviewState) {
  const approvedChanges = Object.values(state.changes).filter((item) => item.approved).length;
  const approvedTasks = Object.values(state.tasks).filter((item) => item.approved).length;
  return {
    approvedChanges,
    approvedTasks,
    emailApproved: state.email.approved,
  };
}
