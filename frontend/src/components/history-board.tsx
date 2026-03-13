"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { AppShell } from "@/components/app-shell";
import { listRuns } from "@/lib/api";
import { formatDate, toneForStatus } from "@/lib/format";
import { WorkflowRunSummary } from "@/lib/types";

// Audit-friendly history view for previously executed workflow runs.
export function HistoryBoard() {
  const [runs, setRuns] = useState<WorkflowRunSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Ignore late async responses after unmount to avoid stale state writes.
    let isActive = true;
    async function load() {
      try {
        setIsLoading(true);
        const history = await listRuns();
        if (!isActive) {
          return;
        }
        setRuns(history);
        setError(null);
      } catch (loadError) {
        if (!isActive) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Failed to load run history.");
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

  return (
    <AppShell
      eyebrow="Run History"
      title="Every workflow run stays auditable."
      description="Track status, timestamps, and executed actions across previous AI reviews so it is obvious what was suggested, approved, rejected, and applied."
    >
      {error ? (
        <div className="mb-4 rounded-3xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-900">
          {error}
        </div>
      ) : null}

      {isLoading ? (
        <div className="grid gap-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="h-32 animate-pulse rounded-[1.5rem] border border-[var(--line)] bg-white/80" />
          ))}
        </div>
      ) : (
        <div className="grid gap-4">
          {runs.map((run) => (
            <Link
              key={run.id}
              href={`/review/${run.id}`}
              className="rounded-[1.5rem] border border-[var(--line)] bg-white/82 p-5 transition hover:border-[var(--accent)] hover:shadow-[0_18px_40px_rgba(31,27,24,0.07)]"
            >
              <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="space-y-2">
                  <div className="flex flex-wrap items-center gap-3">
                    <h2 className="text-2xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                      {run.account_name}
                    </h2>
                    <span className={`rounded-full px-3 py-1 text-xs font-semibold ${toneForStatus(run.status)}`}>
                      {run.status.replaceAll("_", " ")}
                    </span>
                  </div>
                  <p className="text-sm text-[var(--muted)]">{run.opportunity_name}</p>
                </div>

                <div className="grid gap-3 text-sm sm:grid-cols-3">
                  <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Changes</p>
                    <p className="mt-1 font-semibold text-[var(--ink)]">{run.change_count}</p>
                  </div>
                  <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Tasks</p>
                    <p className="mt-1 font-semibold text-[var(--ink)]">{run.task_count}</p>
                  </div>
                  <div className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">Started</p>
                    <p className="mt-1 font-semibold text-[var(--ink)]">{formatDate(run.created_at)}</p>
                  </div>
                </div>
              </div>
            </Link>
          ))}
        </div>
      )}
    </AppShell>
  );
}
