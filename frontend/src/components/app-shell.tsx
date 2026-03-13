import Link from "next/link";
import { ReactNode } from "react";

// Shared page frame that keeps navigation and page titles consistent.
export function AppShell({
  eyebrow,
  title,
  description,
  actions,
  children,
}: {
  eyebrow: string;
  title: string;
  description: string;
  actions?: ReactNode;
  children: ReactNode;
}) {
  return (
    <div className="mx-auto min-h-screen max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      <div className="rounded-[2rem] border border-[var(--line)] bg-[var(--surface)] shadow-[0_30px_80px_rgba(31,27,24,0.08)] backdrop-blur">
        <header className="border-b border-[var(--line)] px-6 py-5 sm:px-8">
          <div className="flex flex-col gap-6 lg:flex-row lg:items-start lg:justify-between">
            <div className="space-y-4">
              <div className="flex flex-wrap items-center gap-3 text-sm uppercase tracking-[0.28em] text-[var(--accent-deep)]">
                <span>{eyebrow}</span>
                <span className="rounded-full border border-[var(--line)] bg-white/80 px-3 py-1 text-[10px] tracking-[0.2em] text-[var(--muted)]">
                  Human Approval First
                </span>
              </div>
              <div className="space-y-2">
                <h1 className="max-w-3xl text-4xl font-semibold tracking-[-0.04em] text-[var(--ink)] sm:text-5xl">
                  {title}
                </h1>
                <p className="max-w-3xl text-base leading-7 text-[var(--muted)] sm:text-lg">
                  {description}
                </p>
              </div>
            </div>

            <div className="flex flex-wrap items-center gap-3">
              <Link
                href="/"
                className="rounded-full border border-[var(--line)] bg-white/90 px-4 py-2 text-sm font-medium text-[var(--ink)] transition hover:border-[var(--accent)] hover:text-[var(--accent)]"
              >
                Opportunities
              </Link>
              <Link
                href="/history"
                className="rounded-full border border-[var(--line)] bg-white/90 px-4 py-2 text-sm font-medium text-[var(--ink)] transition hover:border-[var(--accent)] hover:text-[var(--accent)]"
              >
                Run History
              </Link>
              {actions}
            </div>
          </div>
        </header>

        <main className="px-6 py-6 sm:px-8 sm:py-8">{children}</main>
      </div>
    </div>
  );
}
