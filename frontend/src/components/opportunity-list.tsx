"use client";

import Link from "next/link";
import { useDeferredValue, useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { listOpportunities, listTranscriptScenarios } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import { OpportunitySummary, TranscriptScenario } from "@/lib/types";

// Landing-page portfolio view for selecting a demo opportunity.
export function OpportunityList() {
  const [opportunities, setOpportunities] = useState<OpportunitySummary[]>([]);
  const [scenarios, setScenarios] = useState<TranscriptScenario[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  // Defer filtering slightly so typing stays responsive with larger lists.
  const deferredQuery = useDeferredValue(query);

  useEffect(() => {
    let isActive = true;
    async function load() {
      try {
        setIsLoading(true);
        const [opportunityList, transcriptList] = await Promise.all([
          listOpportunities(),
          listTranscriptScenarios(),
        ]);
        if (!isActive) {
          return;
        }
        setOpportunities(opportunityList);
        setScenarios(transcriptList);
        setError(null);
      } catch (loadError) {
        if (!isActive) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Failed to load opportunities.");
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
  }, []);

  const normalizedQuery = deferredQuery.trim().toLowerCase();
  const filteredOpportunities = opportunities.filter((opportunity) => {
    if (!normalizedQuery) {
      return true;
    }
    // Search across the main fields a seller would use to find an opportunity quickly.
    const haystack = [
      opportunity.account_name,
      opportunity.opportunity_name,
      opportunity.owner_name,
      opportunity.stage,
      opportunity.risk_level,
    ]
      .join(" ")
      .toLowerCase();
    return haystack.includes(normalizedQuery);
  });

  const totalPipeline = filteredOpportunities.reduce((sum, item) => sum + item.amount, 0);
  const highRiskCount = filteredOpportunities.filter((item) => item.risk_level === "High").length;

  return (
    <AppShell
      eyebrow="Portfolio Demo"
      title="Call transcripts in, review-ready CRM updates out."
      description="Pick a seeded opportunity, paste a transcript or load a sample, and review every AI-suggested update before it touches the demo CRM."
      actions={
        <div className="rounded-full bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-white shadow-[0_12px_30px_rgba(216,95,61,0.28)]">
          {scenarios.length} sample transcripts
        </div>
      }
    >
      <section className="grid gap-4 lg:grid-cols-[1.2fr_0.8fr]">
        <div className="rounded-[1.75rem] border border-[var(--line)] bg-[var(--surface-strong)] p-5 shadow-sm">
          <div className="flex flex-col gap-5 sm:flex-row sm:items-end sm:justify-between">
            <div className="space-y-2">
              <p className="text-xs uppercase tracking-[0.24em] text-[var(--muted)]">Pipeline View</p>
              <div className="text-3xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                {formatCurrency(totalPipeline)}
              </div>
              <p className="text-sm text-[var(--muted)]">
                {filteredOpportunities.length} opportunities loaded, {highRiskCount} flagged as high risk.
              </p>
            </div>

            <label className="block w-full sm:max-w-sm">
              <span className="mb-2 block text-sm font-medium text-[var(--muted)]">Search by account, owner, or stage</span>
              <input
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                placeholder="Acme, Jordan, Proposal..."
                className="w-full rounded-2xl border border-[var(--line)] bg-white/90 px-4 py-3 text-sm text-[var(--ink)] outline-none transition placeholder:text-[var(--muted)] focus:border-[var(--accent)]"
              />
            </label>
          </div>
        </div>

        <div className="rounded-[1.75rem] border border-[var(--line)] bg-[linear-gradient(140deg,rgba(216,95,61,0.16),rgba(141,61,39,0.04))] p-5 shadow-sm">
          <p className="text-xs uppercase tracking-[0.24em] text-[var(--accent-deep)]">Workflow</p>
          <div className="mt-3 grid gap-3 text-sm text-[var(--ink)]">
              {/* Highlight the human-in-the-loop steps before a user starts a run. */}
            {["Normalize transcript", "Extract evidence-backed facts", "Pause for human approval", "Apply only approved actions"].map((step, index) => (
              <div key={step} className="flex items-start gap-3 rounded-2xl bg-white/75 px-4 py-3">
                <span className="mt-0.5 flex h-6 w-6 items-center justify-center rounded-full bg-[var(--accent)] text-xs font-semibold text-white">
                  {index + 1}
                </span>
                <span>{step}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mt-6 space-y-4">
        {error ? (
          <div className="rounded-3xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-900">
            {error}
          </div>
        ) : null}

        {isLoading ? (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 6 }).map((_, index) => (
              <div key={index} className="h-56 animate-pulse rounded-[1.75rem] border border-[var(--line)] bg-white/70" />
            ))}
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {filteredOpportunities.map((opportunity) => {
              const scenarioCount = scenarios.filter(
                (scenario) => scenario.opportunity_id === opportunity.id,
              ).length;
              return (
                <Link
                  key={opportunity.id}
                  href={`/opportunities/${opportunity.id}`}
                  className="group rounded-[1.75rem] border border-[var(--line)] bg-white/80 p-5 shadow-sm transition hover:-translate-y-0.5 hover:border-[var(--accent)] hover:shadow-[0_24px_50px_rgba(31,27,24,0.08)]"
                >
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <p className="text-xs uppercase tracking-[0.22em] text-[var(--muted)]">
                        {opportunity.stage}
                      </p>
                      <h2 className="mt-2 text-2xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                        {opportunity.account_name}
                      </h2>
                      <p className="mt-1 text-sm text-[var(--muted)]">{opportunity.opportunity_name}</p>
                    </div>
                    <span className="rounded-full bg-[var(--accent-soft)] px-3 py-1 text-xs font-semibold text-[var(--accent-deep)]">
                      {scenarioCount} samples
                    </span>
                  </div>

                  <div className="mt-5 grid grid-cols-2 gap-3 text-sm">
                    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-3 py-3">
                      <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Amount</p>
                      <p className="mt-1 font-semibold text-[var(--ink)]">{formatCurrency(opportunity.amount)}</p>
                    </div>
                    <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-3 py-3">
                      <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Risk</p>
                      <p className="mt-1 font-semibold text-[var(--ink)]">{opportunity.risk_level}</p>
                    </div>
                  </div>

                  <div className="mt-5 space-y-2 text-sm text-[var(--muted)]">
                    <p>
                      <span className="font-medium text-[var(--ink)]">Decision maker:</span>{" "}
                      {opportunity.decision_maker}
                    </p>
                    <p>
                      <span className="font-medium text-[var(--ink)]">Next step:</span>{" "}
                      {opportunity.next_step}
                    </p>
                  </div>

                  <div className="mt-5 inline-flex items-center gap-2 text-sm font-semibold text-[var(--accent-deep)]">
                    Open opportunity
                    <span className="transition group-hover:translate-x-1">→</span>
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </section>
    </AppShell>
  );
}
