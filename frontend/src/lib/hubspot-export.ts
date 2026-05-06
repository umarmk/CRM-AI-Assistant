import { HubSpotExportPreview, HubSpotExportResult } from "@/lib/types";

export interface ExportedLink {
  label: string;
  url: string;
}

export function dealPreviewRows(preview: HubSpotExportPreview): Array<[string, string]> {
  const properties = preview.deal.properties;
  return [
    ["Deal name", properties.dealname || properties.name || "Not set"],
    ["Stage", properties.dealstage || properties.stage || "Not set"],
    ["Amount", properties.amount || "Not set"],
  ];
}

export function previewTaskSummary(preview: HubSpotExportPreview) {
  return {
    countLabel: `${preview.tasks.length} ${preview.tasks.length === 1 ? "task" : "tasks"}`,
    items: preview.tasks.map((task) => ({
      id: task.local_task_id,
      subject: task.subject,
      dueLabel: task.due_label || "No due date",
    })),
  };
}

export function isExportPreviewForRun(
  preview: HubSpotExportPreview | null,
  runId: string | null | undefined,
): preview is HubSpotExportPreview {
  return Boolean(preview && runId && preview.workflow_run_id === runId);
}

export function exportedLinks(result: HubSpotExportResult): ExportedLink[] {
  const links: ExportedLink[] = [];
  if (result.deal?.url) {
    links.push({ label: "Deal", url: result.deal.url });
  }
  if (result.note?.url) {
    links.push({ label: "Note", url: result.note.url });
  }
  for (const task of result.tasks) {
    if (task.url) {
      links.push({ label: `Task: ${task.local_task_id}`, url: task.url });
    }
  }
  return links;
}
