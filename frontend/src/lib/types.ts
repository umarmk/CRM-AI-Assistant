export interface FactValue {
  value: string;
  evidence: string;
  confidence: number;
  rationale: string;
}

export interface ExtractedFacts {
  meeting_outcome: string;
  customer_goals: string[];
  pain_points: string[];
  budget_status: FactValue;
  timeline: FactValue;
  decision_maker: FactValue;
  next_step: FactValue;
  next_step_due: FactValue;
  risk_level: FactValue;
  competitor: FactValue;
  stage_signal: FactValue;
  sentiment: string;
  open_questions: string[];
}

export interface ProposedChangeItem {
  id: string;
  field_name: string;
  label: string;
  current_value: string;
  proposed_value: string;
  confidence: number;
  evidence_snippet: string;
  rationale: string;
  status: string;
  edited_value?: string | null;
}

export interface TaskProposal {
  id: string;
  title: string;
  description: string;
  due_label: string;
  owner_name: string;
  rationale: string;
  evidence_snippet: string;
  confidence: number;
  status: string;
  approved_title?: string | null;
  approved_description?: string | null;
  approved_due_label?: string | null;
}

export interface EmailDraftProposal {
  id: string;
  subject: string;
  body: string;
  rationale: string;
  status: string;
  approved_subject?: string | null;
  approved_body?: string | null;
}

export interface ReviewPackage {
  summary: string;
  extracted_facts: ExtractedFacts;
  validation_flags: string[];
  proposed_changes: ProposedChangeItem[];
  tasks: TaskProposal[];
  email_draft: EmailDraftProposal;
}

export interface OpportunitySummary {
  id: string;
  account_name: string;
  opportunity_name: string;
  owner_name: string;
  stage: string;
  amount: number;
  budget_status: string;
  timeline_status: string;
  decision_maker: string;
  next_step: string;
  risk_level: string;
  competitor: string;
  last_summary: string;
}

export interface OpportunityDetail extends OpportunitySummary {
  notes: string[];
  last_contacted_at?: string | null;
}

export interface TranscriptScenario {
  id: string;
  title: string;
  opportunity_id: string;
  transcript: string;
  expected_outcomes: string[];
}

export interface AuditEntry {
  id: string;
  actor: string;
  event_type: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export interface WorkflowRunSummary {
  id: string;
  opportunity_id: string;
  opportunity_name: string;
  account_name: string;
  status: string;
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
  change_count: number;
  task_count: number;
  applied_count: number;
  trace_url?: string | null;
}

export interface WorkflowRunDetail {
  id: string;
  opportunity: OpportunitySummary;
  status: string;
  transcript: string;
  normalized_transcript?: string | null;
  summary?: string | null;
  validation_flags: string[];
  extracted_facts?: ExtractedFacts | null;
  proposed_changes: ProposedChangeItem[];
  tasks: TaskProposal[];
  email_draft?: EmailDraftProposal | null;
  review_package?: ReviewPackage | null;
  approval_payload?: Record<string, unknown> | null;
  execution_results?: Record<string, unknown> | null;
  audit_entries: AuditEntry[];
  created_at: string;
  updated_at: string;
  completed_at?: string | null;
  trace_url?: string | null;
}

export interface RunCreatePayload {
  opportunity_id: string;
  transcript: string;
  source_type: "pasted" | "meeting_notes" | "uploaded_text";
  source_filename?: string | null;
}

export interface HubSpotExportPreview {
  workflow_run_id: string;
  deal: {
    properties: Record<string, string>;
  };
  note: {
    body: string;
  };
  tasks: HubSpotExportPreviewTask[];
}

export interface HubSpotExportPreviewTask {
  local_task_id: string;
  subject: string;
  body: string;
  due_label: string;
  owner_id: string;
}

export interface HubSpotExportObjectLink {
  id: string;
  url: string;
}

export interface HubSpotExportTaskResult extends HubSpotExportObjectLink {
  local_task_id: string;
}

export interface HubSpotExportResult {
  workflow_run_id: string;
  status: "succeeded" | "failed" | "pending";
  deal?: HubSpotExportObjectLink | null;
  note?: HubSpotExportObjectLink | null;
  tasks: HubSpotExportTaskResult[];
  error_message?: string | null;
  exported_at?: string | null;
}
