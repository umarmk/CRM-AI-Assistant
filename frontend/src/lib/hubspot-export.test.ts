import { describe, expect, it } from "vitest";

import { dealPreviewRows, exportedLinks, isExportPreviewForRun, previewTaskSummary } from "./hubspot-export";
import { HubSpotExportPreview, HubSpotExportResult } from "./types";

const preview: HubSpotExportPreview = {
  workflow_run_id: "run_123",
  deal: {
    properties: {
      dealname: "Acme Expansion",
      dealstage: "Proposal",
      amount: "125000",
    },
  },
  note: {
    body: "Customer wants proposal this week.",
  },
  tasks: [
    {
      local_task_id: "task_1",
      subject: "Send proposal",
      body: "Share final proposal.",
      due_label: "Friday",
      owner_id: "owner_1",
    },
  ],
};

const result: HubSpotExportResult = {
  workflow_run_id: "run_123",
  status: "succeeded",
  deal: { id: "deal_1", url: "https://app.hubspot.com/deals/deal_1" },
  note: { id: "note_1", url: "https://app.hubspot.com/notes/note_1" },
  tasks: [{ local_task_id: "task_1", id: "hubspot_task_1", url: "https://app.hubspot.com/tasks/1" }],
  exported_at: "2026-05-06T10:00:00Z",
};

describe("hubspot export helpers", () => {
  it("maps preview deal properties to display rows", () => {
    expect(dealPreviewRows(preview)).toEqual([
      ["Deal name", "Acme Expansion"],
      ["Stage", "Proposal"],
      ["Amount", "125000"],
    ]);
  });

  it("summarizes preview tasks with count and due labels", () => {
    expect(previewTaskSummary(preview)).toEqual({
      countLabel: "1 task",
      items: [{ id: "task_1", subject: "Send proposal", dueLabel: "Friday" }],
    });
  });

  it("accepts only export previews matching the active workflow run", () => {
    expect(isExportPreviewForRun(preview, "run_123")).toBe(true);
    expect(isExportPreviewForRun(preview, "run_456")).toBe(false);
    expect(isExportPreviewForRun(null, "run_123")).toBe(false);
  });

  it("returns only successful HubSpot links", () => {
    expect(exportedLinks(result)).toEqual([
      { label: "Deal", url: "https://app.hubspot.com/deals/deal_1" },
      { label: "Note", url: "https://app.hubspot.com/notes/note_1" },
      { label: "Task: task_1", url: "https://app.hubspot.com/tasks/1" },
    ]);
  });
});
