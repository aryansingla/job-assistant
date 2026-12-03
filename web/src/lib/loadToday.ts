import { readFile } from "fs/promises";
import path from "path";
import type { TodayPayload } from "./types";

const empty: TodayPayload = {
  generated_at: null,
  prefs_prompt: "Waiting for first scan…",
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

export async function loadToday(): Promise<TodayPayload> {
  try {
    const file = path.join(process.cwd(), "data", "today.json");
    const raw = await readFile(file, "utf8");
    return { ...empty, ...JSON.parse(raw) } as TodayPayload;
  } catch {
    return empty;
  }
}
