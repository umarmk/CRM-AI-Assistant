"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { ChangeEvent, useEffect, useState, useTransition } from "react";

import { AppShell } from "@/components/app-shell";
import { createRun, getOpportunity, listTranscriptScenarios } from "@/lib/api";
import { formatCurrency, formatDate } from "@/lib/format";
import { OpportunityDetail, TranscriptScenario } from "@/lib/types";

// Opportunity detail and transcript submission workspace for starting a run.
export function TranscriptStudio({ opportunityId }: { opportunityId: string }) {
  const router = useRouter();
  const [opportunity, setOpportunity] = useState<OpportunityDetail | null>(null);
  const [scenarios, setScenarios] = useState<TranscriptScenario[]>([]);
  const [transcript, setTranscript] = useState("");
  const [sourceType, setSourceType] = useState<"pasted" | "meeting_notes" | "uploaded_text">(
    "pasted",
  );
  const [sourceFilename, setSourceFilename] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    // Ignore late async responses after navigation or unmount.
    let isActive = true;
    async function load() {
      try {
        setIsLoading(true);
        const [loadedOpportunity, allScenarios] = await Promise.all([
          getOpportunity(opportunityId),
          listTranscriptScenarios(),
        ]);
        if (!isActive) {
          return;
        }
        setOpportunity(loadedOpportunity);
        setScenarios(allScenarios.filter((item) => item.opportunity_id === opportunityId));
        setError(null);
      } catch (loadError) {
        if (!isActive) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Failed to load opportunity.");
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      }
    }

    void load();
    return () => {
      isActive = false;
    };
  }, [opportunityId]);

  // Accept small plain-text uploads and treat their contents like pasted transcripts.
  async function handleFileUpload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    if (file.size > 100_000) {
      setError("Only plain text files up to 100 KB are supported.");
      return;
    }
    const text = await file.text();
    setTranscript(text);
    setSourceType("uploaded_text");
    setSourceFilename(file.name);
    setError(null);
  }

  // Start the workflow and route straight to the review screen for that run.
  function submitTranscript() {
    startTransition(async () => {
      try {
        const run = await createRun({
          opportunity_id: opportunityId,
          transcript,
          source_type: sourceType,
          source_filename: sourceFilename,
        });
        router.push(`/review/${run.id}`);
      } catch (submitError) {
        setError(submitError instanceof Error ? submitError.message : "Failed to start the run.");
      }
    });
  }

  return (
    <AppShell
      eyebrow="Opportunity Detail"
      title={opportunity?.account_name ?? "Loading opportunity..."}
      description="Review the current demo CRM record, choose a transcript source, and launch the LangGraph workflow that pauses for human approval before any write happens."
      actions={
        <Link
          href="/history"
          className="rounded-full bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-white shadow-[0_12px_30px_rgba(216,95,61,0.28)]"
        >
          View Run History
        </Link>
      }
    >
      {error ? (
        <div className="mb-4 rounded-3xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-900">
          {error}
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
        <section className="space-y-4 rounded-[1.75rem] border border-[var(--line)] bg-white/78 p-5 shadow-sm">
          {isLoading || !opportunity ? (
            <div className="h-80 animate-pulse rounded-[1.25rem] bg-stone-100" />
          ) : (
            <>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <p className="text-xs uppercase tracking-[0.24em] text-[var(--muted)]">
                    {opportunity.stage}
                  </p>
                  <h2 className="mt-2 text-3xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                    {opportunity.opportunity_name}
                  </h2>
                  <p className="mt-1 text-sm text-[var(--muted)]">
                    Owned by {opportunity.owner_name}
                  </p>
                </div>
                <div className="rounded-2xl bg-[var(--accent-soft)] px-4 py-3 text-right">
                  <p className="text-xs uppercase tracking-[0.2em] text-[var(--accent-deep)]">
                    Pipeline Value
                  </p>
                  <p className="mt-1 text-xl font-semibold text-[var(--ink)]">
                    {formatCurrency(opportunity.amount)}
                  </p>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                {[
                  ["Budget", opportunity.budget_status],
                  ["Timeline", opportunity.timeline_status],
                  ["Decision maker", opportunity.decision_maker],
                  ["Next step", opportunity.next_step],
                  ["Risk", opportunity.risk_level],
                  ["Competitor", opportunity.competitor],
                ].map(([label, value]) => (
                  <div
                    key={label}
                    className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4"
                  >
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">{label}</p>
                    <p className="mt-2 text-sm font-medium text-[var(--ink)]">{value}</p>
                  </div>
                ))}
              </div>

              <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
                <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Last CRM summary</p>
                <p className="mt-2 text-sm leading-7 text-[var(--ink)]">{opportunity.last_summary}</p>
                <p className="mt-3 text-xs uppercase tracking-[0.16em] text-[var(--muted)]">
                  Last touched {formatDate(opportunity.last_contacted_at)}
                </p>
              </div>

              <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
                <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Account notes</p>
                <div className="mt-3 space-y-2 text-sm text-[var(--ink)]">
                  {opportunity.notes.map((note) => (
                    <div key={note} className="rounded-2xl bg-white/85 px-3 py-3">
                      {note}
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </section>

        <section className="space-y-4 rounded-[1.75rem] border border-[var(--line)] bg-white/82 p-5 shadow-sm">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="text-xs uppercase tracking-[0.24em] text-[var(--muted)]">Transcript Input</p>
              <h2 className="mt-2 text-3xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                Prepare the AI review package
              </h2>
            </div>
            <div className="rounded-full border border-[var(--line)] bg-[var(--surface)] px-4 py-2 text-xs uppercase tracking-[0.18em] text-[var(--muted)]">
              {transcript.length} characters
            </div>
          </div>

          <div className="grid gap-3 rounded-[1.5rem] border border-[var(--line)] bg-[var(--surface)] p-4">
            <div className="flex flex-wrap items-center gap-3">
              <label className="rounded-full border border-[var(--line)] bg-white px-4 py-2 text-sm font-medium text-[var(--ink)]">
                <input type="file" accept=".txt,text/plain" className="hidden" onChange={handleFileUpload} />
                Upload .txt transcript
              </label>
              <button
                type="button"
                onClick={() => {
                  setSourceType("meeting_notes");
                  setSourceFilename(null);
                }}
                className="rounded-full border border-[var(--line)] bg-white px-4 py-2 text-sm font-medium text-[var(--ink)]"
              >
                Mark as meeting notes
              </button>
            </div>

            <textarea
              value={transcript}
              onChange={(event) => {
                setTranscript(event.target.value);
                if (sourceType !== "uploaded_text") {
                  setSourceType("pasted");
                }
              }}
              placeholder="Paste your call transcript or meeting notes here..."
              className="min-h-[280px] w-full rounded-[1.25rem] border border-[var(--line)] bg-white px-4 py-4 text-sm leading-7 text-[var(--ink)] outline-none transition placeholder:text-[var(--muted)] focus:border-[var(--accent)]"
            />

            <div className="flex flex-wrap items-center justify-between gap-3 text-sm text-[var(--muted)]">
              <span>
                Source: <span className="font-medium text-[var(--ink)]">{sourceType}</span>
                {sourceFilename ? ` · ${sourceFilename}` : ""}
              </span>
              <button
                type="button"
                onClick={submitTranscript}
                disabled={!transcript.trim() || isPending}
                className="rounded-full bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(216,95,61,0.24)] transition hover:bg-[var(--accent-deep)] disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isPending ? "Running AI review..." : "Run AI Review"}
              </button>
            </div>
          </div>

          <div className="rounded-[1.5rem] border border-[var(--line)] bg-[linear-gradient(145deg,rgba(216,95,61,0.14),rgba(255,255,255,0.72))] p-4">
            <p className="text-xs uppercase tracking-[0.24em] text-[var(--accent-deep)]">Sample transcript scenarios</p>
            <div className="mt-4 grid gap-3">
              {scenarios.length === 0 ? (
                <div className="rounded-2xl bg-white/80 px-4 py-3 text-sm text-[var(--muted)]">
                  No curated scenarios attached to this opportunity yet.
                </div>
              ) : (
                scenarios.map((scenario) => (
                  <button
                    key={scenario.id}
                    type="button"
                    onClick={() => {
                      setTranscript(scenario.transcript);
                      setSourceType("pasted");
                      setSourceFilename(null);
                    }}
                    className="rounded-2xl border border-[var(--line)] bg-white/80 px-4 py-4 text-left transition hover:border-[var(--accent)]"
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div>
                        <p className="font-semibold text-[var(--ink)]">{scenario.title}</p>
                        <p className="mt-2 text-sm leading-6 text-[var(--muted)]">
                          {scenario.expected_outcomes.join(" ")}
                        </p>
                      </div>
                      <span className="rounded-full bg-[var(--accent-soft)] px-3 py-1 text-xs font-semibold text-[var(--accent-deep)]">
                        Load
                      </span>
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </section>
      </div>
    </AppShell>
  );
}
