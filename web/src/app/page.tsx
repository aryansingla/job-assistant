"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import type { TodayPayload } from "@/lib/types";

const empty: TodayPayload = {
  generated_at: null,
  prefs_prompt: "Loading…",
  stats: {
    scanned: 0,
    matched: 0,
    shown: 0,
    emailed: 0,
    queued: 0,
    by_track: {},
    by_source: {},
  },
  jobs: [],
  emails: [],
};

const trackColor: Record<string, string> = {
  india: "#3ecf8e",
  us_visa: "#5b9cff",
  global_remote: "#f0b429",
};

export default function HomePage() {
  const [data, setData] = useState<TodayPayload>(empty);

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_BASE_PATH || "/job-assistant";
    fetch(`${base}/data/today.json?t=${Date.now()}`)
      .then((r) => r.json())
      .then((j) => setData({ ...empty, ...j }))
      .catch(() => setData({ ...empty, prefs_prompt: "Could not load today's jobs yet." }));
  }, []);

  const when = data.generated_at
    ? new Date(data.generated_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })
    : "Not scanned yet";

  return (
    <main className="mx-auto max-w-6xl px-4 py-8 sm:px-6">
      <header className="mb-8 flex flex-col gap-4 border-b border-[var(--line)] pb-6 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.2em] text-[var(--muted)]">Personal job assistant</p>
          <h1 className="mt-1 text-3xl font-semibold tracking-tight sm:text-4xl" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
            Aryan Job Assistant
          </h1>
          <p className="mt-2 max-w-2xl text-[var(--muted)]">
            The bot finds matching jobs and emails recruiters. You apply from this list — you do not hunt manually.
          </p>
        </div>
        <div className="flex gap-3">
          <Link href="/prefs/" className="rounded-md border border-[var(--line)] bg-[var(--panel)] px-4 py-2 text-sm hover:border-[var(--accent)]">
            Edit preferences
          </Link>
          <a href="#jobs" className="rounded-md bg-[var(--accent)] px-4 py-2 text-sm font-semibold text-[#062216]">
            Today&apos;s jobs
          </a>
        </div>
      </header>

      <section className="mb-8 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        {[
          ["Last scan", when],
          ["Matched", String(data.stats.matched)],
          ["Shown today", String(data.stats.shown)],
          ["Emails sent", String(data.stats.emailed)],
          ["Apply packs", String(data.stats.queued)],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg border border-[var(--line)] bg-[var(--panel)] p-4">
            <div className="text-xs uppercase tracking-wide text-[var(--muted)]">{label}</div>
            <div className="mt-1 text-xl font-semibold">{value}</div>
          </div>
        ))}
      </section>

      <section className="mb-8 rounded-lg border border-[var(--line)] bg-[var(--panel)] p-5">
        <div className="mb-2 flex items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">Your search prompt</h2>
          <Link href="/prefs/" className="text-sm text-[var(--accent-2)] hover:underline">
            Change
          </Link>
        </div>
        <pre className="whitespace-pre-wrap text-sm leading-relaxed text-[var(--muted)]">{data.prefs_prompt}</pre>
      </section>

      <section id="jobs" className="mb-10">
        <div className="mb-4 flex items-end justify-between gap-3">
          <div>
            <h2 className="text-xl font-semibold">Jobs found for you</h2>
            <p className="text-sm text-[var(--muted)]">Open a link and apply. Already filtered to your prompt.</p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            {Object.entries(data.stats.by_track || {}).map(([track, n]) => (
              <span key={track} className="rounded-full border border-[var(--line)] px-2 py-1" style={{ color: trackColor[track] || "#fff" }}>
                {track}: {n}
              </span>
            ))}
          </div>
        </div>

        {data.jobs.length === 0 ? (
          <div className="rounded-lg border border-dashed border-[var(--line)] bg-[var(--panel-2)] p-8 text-center text-[var(--muted)]">
            No jobs yet. Run a scan or wait for the daily job.
          </div>
        ) : (
          <ul className="space-y-3">
            {data.jobs.map((job) => (
              <li key={job.id} className="rounded-lg border border-[var(--line)] bg-[var(--panel)] p-4 transition hover:border-[var(--accent-2)]">
                <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded px-2 py-0.5 text-xs font-medium" style={{ background: "#1a2740", color: trackColor[job.track] || "#fff" }}>
                        {job.track}
                      </span>
                      <span className="text-xs text-[var(--muted)]">{job.source}</span>
                      {job.status ? <span className="text-xs text-[var(--warn)]">{job.status}</span> : null}
                    </div>
                    <h3 className="mt-1 truncate text-lg font-semibold">{job.title}</h3>
                    <p className="text-sm text-[var(--muted)]">
                      {job.company}
                      {job.location ? ` · ${job.location}` : ""}
                      {job.salary ? ` · ${job.salary}` : ""}
                    </p>
                    <p className="mt-1 text-xs text-[var(--muted)]">{job.why}</p>
                  </div>
                  <a
                    href={job.url}
                    target="_blank"
                    rel="noreferrer"
                    className="shrink-0 rounded-md bg-[var(--accent)] px-4 py-2 text-center text-sm font-semibold text-[#062216]"
                  >
                    Apply
                  </a>
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="mb-8">
        <h2 className="mb-3 text-xl font-semibold">Recruiter emails sent</h2>
        {data.emails.length === 0 ? (
          <p className="text-sm text-[var(--muted)]">None yet for this run.</p>
        ) : (
          <ul className="space-y-2">
            {data.emails.map((e, i) => (
              <li key={`${e.to}-${i}`} className="rounded-md border border-[var(--line)] bg-[var(--panel)] px-4 py-3 text-sm">
                <div className="font-medium">{e.subject}</div>
                <div className="text-[var(--muted)]">
                  to {e.to} · {e.company} · {e.title}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </main>
  );
}
