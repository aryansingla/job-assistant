"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

export default function PrefsPage() {
  const [prompt, setPrompt] = useState("Loading preferences…");

  useEffect(() => {
    const base = process.env.NEXT_PUBLIC_BASE_PATH || "/job-assistant";
    fetch(`${base}/prefs.yaml?t=${Date.now()}`)
      .then((r) => r.text())
      .then((raw) => {
        const m = raw.match(/prompt:\s*\|\s*\n([\s\S]*?)(\n[a-zA-Z_]+:|$)/);
        if (m) {
          const body = m[1]
            .split("\n")
            .map((line) => line.replace(/^ {2}/, ""))
            .join("\n")
            .trim();
          setPrompt(body || raw);
        } else {
          setPrompt(raw);
        }
      })
      .catch(() => setPrompt("Could not load prefs.yaml"));
  }, []);

  return (
    <main className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
      <Link href="/" className="text-sm text-[var(--accent-2)] hover:underline">
        ← Back to jobs
      </Link>
      <h1 className="mt-4 text-3xl font-semibold" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
        Preference prompt
      </h1>
      <p className="mt-2 text-[var(--muted)]">
        This drives the daily scanner. Edit <code className="text-[var(--accent)]">prefs.yaml</code> in the repo (or ask me
        in chat). Next scan refreshes the job list automatically.
      </p>

      <section className="mt-6 rounded-lg border border-[var(--line)] bg-[var(--panel)] p-5">
        <h2 className="mb-3 text-sm uppercase tracking-wide text-[var(--muted)]">Active prompt</h2>
        <pre className="whitespace-pre-wrap text-sm leading-relaxed">{prompt}</pre>
      </section>
    </main>
  );
}
