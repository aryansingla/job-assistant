import Link from "next/link";
import { readFile } from "fs/promises";
import path from "path";
import { load as loadYaml } from "js-yaml";

export const dynamic = "force-dynamic";

async function loadPrefsText() {
  const candidates = [
    path.join(process.cwd(), "prefs.yaml"),
    path.join(process.cwd(), "..", "prefs.yaml"),
  ];
  for (const file of candidates) {
    try {
      return await readFile(file, "utf8");
    } catch {
      /* try next */
    }
  }
  return "# prefs.yaml not found";
}

export default async function PrefsPage() {
  const raw = await loadPrefsText();
  let prompt = "";
  try {
    const doc = loadYaml(raw) as { prompt?: string };
    prompt = doc?.prompt || raw;
  } catch {
    prompt = raw;
  }

  return (
    <main className="mx-auto max-w-3xl px-4 py-8 sm:px-6">
      <Link href="/" className="text-sm text-[var(--accent-2)] hover:underline">
        ← Back to jobs
      </Link>
      <h1 className="mt-4 text-3xl font-semibold" style={{ fontFamily: '"IBM Plex Serif", serif' }}>
        Preference prompt
      </h1>
      <p className="mt-2 text-[var(--muted)]">
        This is what the daily scanner optimizes for. Edit <code className="text-[var(--accent)]">prefs.yaml</code> in the
        repo (or ask me in chat to change it). Next scan uses the new prompt automatically — you still do not search manually.
      </p>

      <section className="mt-6 rounded-lg border border-[var(--line)] bg-[var(--panel)] p-5">
        <h2 className="mb-3 text-sm uppercase tracking-wide text-[var(--muted)]">Active prompt</h2>
        <pre className="whitespace-pre-wrap text-sm leading-relaxed">{prompt.trim()}</pre>
      </section>

      <section className="mt-6 rounded-lg border border-[var(--line)] bg-[var(--panel-2)] p-5 text-sm text-[var(--muted)]">
        <p className="font-medium text-[var(--text)]">How updates work</p>
        <ol className="mt-2 list-decimal space-y-1 pl-5">
          <li>Change goals in <code>prefs.yaml</code> (India 25 LPA / remote $100k / US visa / YC).</li>
          <li>Daily Action (or local <code>python -m jobhunt</code>) scans ATS + full YC hiring directory.</li>
          <li>Results land on the home page with Apply links + recruiter emails logged.</li>
        </ol>
      </section>
    </main>
  );
}
