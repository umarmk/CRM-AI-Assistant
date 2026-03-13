"use client";

import { useEffect, useState, useTransition } from "react";

import { AppShell } from "@/components/app-shell";
import { approveRun, getRun } from "@/lib/api";
import { formatDate, toneForStatus } from "@/lib/format";
import { buildApprovalPayload, createInitialReviewState, ReviewState, selectedCounts } from "@/lib/review";
import { WorkflowRunDetail } from "@/lib/types";

// Human review workspace for approving or rejecting generated CRM actions.
export function ReviewWorkbench({ runId }: { runId: string }) {
  const [run, setRun] = useState<WorkflowRunDetail | null>(null);
  const [reviewState, setReviewState] = useState<ReviewState | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isPending, startTransition] = useTransition();

  useEffect(() => {
    // Ignore late async responses after the component unmounts or the route changes.
    let isActive = true;
    async function load() {
      try {
        setIsLoading(true);
        const loadedRun = await getRun(runId);
        if (!isActive) {
          return;
        }
        setRun(loadedRun);
        setReviewState(createInitialReviewState(loadedRun));
        setError(null);
      } catch (loadError) {
        if (!isActive) {
          return;
        }
        setError(loadError instanceof Error ? loadError.message : "Failed to load workflow run.");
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
  }, [runId]);

  // Submit the overall approval decision together with any inline reviewer edits.
  function submitDecision(decision: "approve" | "reject") {
    if (!run || !reviewState) {
      return;
    }

    startTransition(async () => {
      try {
        const updatedRun = await approveRun(run.id, buildApprovalPayload(run, reviewState, decision));
        setRun(updatedRun);
        setReviewState(createInitialReviewState(updatedRun));
        setError(null);
      } catch (submitError) {
        setError(submitError instanceof Error ? submitError.message : "Failed to update approval.");
      }
    });
  }

  // Keep the approval summary cards in sync with the current toggle state.
  const counts = reviewState ? selectedCounts(reviewState) : null;

  return (
    <AppShell
      eyebrow="Review Package"
      title={run ? `${run.opportunity.account_name} review` : "Loading review..."}
      description="Inspect the summary, evidence-backed field updates, task suggestions, and email draft. Only the items you approve are allowed to execute."
      actions={
        run ? (
          <div className={`rounded-full px-4 py-2 text-sm font-semibold ${toneForStatus(run.status)}`}>
            {run.status.replaceAll("_", " ")}
          </div>
        ) : null
      }
    >
      {error ? (
        <div className="mb-4 rounded-3xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-900">
          {error}
        </div>
      ) : null}

      {isLoading || !run || !reviewState ? (
        <div className="grid gap-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="h-40 animate-pulse rounded-[1.5rem] border border-[var(--line)] bg-white/80" />
          ))}
        </div>
      ) : (
        <div className="space-y-6">
          <section className="grid gap-4 lg:grid-cols-[1.15fr_0.85fr]">
            <div className="rounded-[1.75rem] border border-[var(--line)] bg-white/82 p-5 shadow-sm">
              <p className="text-xs uppercase tracking-[0.24em] text-[var(--muted)]">Meeting Summary</p>
              <h2 className="mt-3 text-3xl font-semibold tracking-[-0.04em] text-[var(--ink)]">
                {run.review_package?.summary ?? run.summary ?? "Summary unavailable"}
              </h2>
              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {[
                  ["Started", formatDate(run.created_at)],
                  ["Outcome", run.review_package?.extracted_facts.meeting_outcome ?? "Unknown"],
                  ["Sentiment", run.review_package?.extracted_facts.sentiment ?? "Unknown"],
                  ["Transcript size", `${run.transcript.length} chars`],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl border border-[var(--line)] bg-[var(--surface)] px-4 py-4">
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">{label}</p>
                    <p className="mt-2 text-sm font-medium text-[var(--ink)]">{value}</p>
                  </div>
                ))}
              </div>
            </div>

            <div className="rounded-[1.75rem] border border-[var(--line)] bg-[linear-gradient(145deg,rgba(216,95,61,0.14),rgba(255,255,255,0.72))] p-5 shadow-sm">
              <p className="text-xs uppercase tracking-[0.24em] text-[var(--accent-deep)]">Approval Scope</p>
              <div className="mt-4 grid gap-3">
                {[
                  ["CRM updates", counts?.approvedChanges ?? 0],
                  ["Follow-up tasks", counts?.approvedTasks ?? 0],
                  ["Email draft", counts?.emailApproved ? "Approved" : "Rejected"],
                ].map(([label, value]) => (
                  <div key={label} className="rounded-2xl bg-white/82 px-4 py-4">
                    <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">{label}</p>
                    <p className="mt-2 text-lg font-semibold text-[var(--ink)]">{value}</p>
                  </div>
                ))}
              </div>

              <div className="mt-5 space-y-2">
                {(run.review_package?.validation_flags ?? []).map((flag) => (
                  <div key={flag} className="rounded-2xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950">
                    {flag}
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section className="rounded-[1.75rem] border border-[var(--line)] bg-white/82 p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <h3 className="text-2xl font-semibold tracking-[-0.04em] text-[var(--ink)]">Proposed CRM changes</h3>
              <span className="text-sm text-[var(--muted)]">{run.review_package?.proposed_changes.length ?? 0} items</span>
            </div>
            <div className="mt-4 grid gap-4">
              {(run.review_package?.proposed_changes ?? []).map((change) => {
                const state = reviewState.changes[change.id];
                return (
                  <div key={change.id} className="rounded-[1.5rem] border border-[var(--line)] bg-[var(--surface)] p-4">
                    <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
                      <div className="space-y-3">
                        <div>
                          <p className="text-xs uppercase tracking-[0.2em] text-[var(--muted)]">{change.label}</p>
                          <p className="mt-2 text-lg font-semibold text-[var(--ink)]">
                            {change.current_value} → {change.proposed_value}
                          </p>
                        </div>
                        <p className="text-sm leading-7 text-[var(--muted)]">{change.rationale}</p>
                        <div className="rounded-2xl border border-[var(--line)] bg-white/82 px-4 py-3 text-sm text-[var(--ink)]">
                          “{change.evidence_snippet}”
                        </div>
                      </div>

                      <div className="grid w-full gap-3 lg:max-w-sm">
                        <label className="flex items-center gap-3 rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm font-medium text-[var(--ink)]">
                          <input
                            type="checkbox"
                            checked={state?.approved ?? true}
                            disabled={run.status !== "awaiting_approval"}
                            onChange={(event) =>
                              setReviewState((current) =>
                                current
                                  ? {
                                      ...current,
                                      changes: {
                                        ...current.changes,
                                        [change.id]: {
                                          ...current.changes[change.id],
                                          approved: event.target.checked,
                                        },
                                      },
                                    }
                                  : current,
                              )
                            }
                          />
                          Approve this update
                        </label>
                        <input
                          value={state?.editedValue ?? change.proposed_value}
                          disabled={run.status !== "awaiting_approval"}
                          onChange={(event) =>
                            setReviewState((current) =>
                              current
                                ? {
                                    ...current,
                                    changes: {
                                      ...current.changes,
                                      [change.id]: {
                                        ...current.changes[change.id],
                                        editedValue: event.target.value,
                                      },
                                    },
                                  }
                                : current,
                            )
                          }
                          className="rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                        />
                        <p className="text-xs uppercase tracking-[0.16em] text-[var(--muted)]">
                          Confidence {Math.round(change.confidence * 100)}%
                        </p>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </section>

          <section className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
            <div className="rounded-[1.75rem] border border-[var(--line)] bg-white/82 p-5 shadow-sm">
              <h3 className="text-2xl font-semibold tracking-[-0.04em] text-[var(--ink)]">Follow-up tasks</h3>
              <div className="mt-4 grid gap-4">
                {(run.review_package?.tasks ?? []).map((task) => {
                  const state = reviewState.tasks[task.id];
                  return (
                    <div key={task.id} className="rounded-[1.5rem] border border-[var(--line)] bg-[var(--surface)] p-4">
                      <label className="flex items-center gap-3 text-sm font-medium text-[var(--ink)]">
                        <input
                          type="checkbox"
                          checked={state?.approved ?? true}
                          disabled={run.status !== "awaiting_approval"}
                          onChange={(event) =>
                            setReviewState((current) =>
                              current
                                ? {
                                    ...current,
                                    tasks: {
                                      ...current.tasks,
                                      [task.id]: {
                                        ...current.tasks[task.id],
                                        approved: event.target.checked,
                                      },
                                    },
                                  }
                                : current,
                            )
                          }
                        />
                        Approve task
                      </label>
                      <div className="mt-4 grid gap-3">
                        <input
                          value={state?.editedTitle ?? task.title}
                          disabled={run.status !== "awaiting_approval"}
                          onChange={(event) =>
                            setReviewState((current) =>
                              current
                                ? {
                                    ...current,
                                    tasks: {
                                      ...current.tasks,
                                      [task.id]: {
                                        ...current.tasks[task.id],
                                        editedTitle: event.target.value,
                                      },
                                    },
                                  }
                                : current,
                            )
                          }
                          className="rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm font-medium text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                        />
                        <textarea
                          value={state?.editedDescription ?? task.description}
                          disabled={run.status !== "awaiting_approval"}
                          onChange={(event) =>
                            setReviewState((current) =>
                              current
                                ? {
                                    ...current,
                                    tasks: {
                                      ...current.tasks,
                                      [task.id]: {
                                        ...current.tasks[task.id],
                                        editedDescription: event.target.value,
                                      },
                                    },
                                  }
                                : current,
                            )
                          }
                          className="min-h-24 rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                        />
                        <input
                          value={state?.editedDueLabel ?? task.due_label}
                          disabled={run.status !== "awaiting_approval"}
                          onChange={(event) =>
                            setReviewState((current) =>
                              current
                                ? {
                                    ...current,
                                    tasks: {
                                      ...current.tasks,
                                      [task.id]: {
                                        ...current.tasks[task.id],
                                        editedDueLabel: event.target.value,
                                      },
                                    },
                                  }
                                : current,
                            )
                          }
                          className="rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                        />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            <div className="rounded-[1.75rem] border border-[var(--line)] bg-white/82 p-5 shadow-sm">
              <h3 className="text-2xl font-semibold tracking-[-0.04em] text-[var(--ink)]">Follow-up email draft</h3>
              <div className="mt-4 space-y-4 rounded-[1.5rem] border border-[var(--line)] bg-[var(--surface)] p-4">
                <label className="flex items-center gap-3 text-sm font-medium text-[var(--ink)]">
                  <input
                    type="checkbox"
                    checked={reviewState.email.approved}
                    disabled={run.status !== "awaiting_approval"}
                    onChange={(event) =>
                      setReviewState((current) =>
                        current
                          ? {
                              ...current,
                              email: {
                                ...current.email,
                                approved: event.target.checked,
                              },
                            }
                          : current,
                      )
                    }
                  />
                  Approve email draft
                </label>

                <input
                  value={reviewState.email.subject}
                  disabled={run.status !== "awaiting_approval"}
                  onChange={(event) =>
                    setReviewState((current) =>
                      current
                        ? {
                            ...current,
                            email: {
                              ...current.email,
                              subject: event.target.value,
                            },
                          }
                        : current,
                    )
                  }
                  className="w-full rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm font-medium text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                />

                <textarea
                  value={reviewState.email.body}
                  disabled={run.status !== "awaiting_approval"}
                  onChange={(event) =>
                    setReviewState((current) =>
                      current
                        ? {
                            ...current,
                            email: {
                              ...current.email,
                              body: event.target.value,
                            },
                          }
                        : current,
                    )
                  }
                  className="min-h-[280px] w-full rounded-2xl border border-[var(--line)] bg-white px-4 py-3 text-sm leading-7 text-[var(--ink)] outline-none focus:border-[var(--accent)]"
                />
              </div>
            </div>
          </section>

          <section className="flex flex-wrap items-center justify-end gap-3">
            <button
              type="button"
              disabled={run.status !== "awaiting_approval" || isPending}
              onClick={() => submitDecision("reject")}
              className="rounded-full border border-rose-200 bg-rose-50 px-5 py-3 text-sm font-semibold text-rose-900 transition hover:bg-rose-100 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isPending ? "Updating..." : "Reject All"}
            </button>
            <button
              type="button"
              disabled={run.status !== "awaiting_approval" || isPending}
              onClick={() => submitDecision("approve")}
              className="rounded-full bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-white shadow-[0_14px_30px_rgba(216,95,61,0.24)] transition hover:bg-[var(--accent-deep)] disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isPending ? "Applying approval..." : "Approve Selected"}
            </button>
          </section>
        </div>
      )}
    </AppShell>
  );
}
