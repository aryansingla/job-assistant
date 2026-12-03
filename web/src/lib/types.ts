export type JobRow = {
  id: string;
  title: string;
  company: string;
  location: string;
  salary: string;
  track: string;
  source: string;
  url: string;
  why: string;
  status?: string;
};

export type EmailRow = {
  to: string;
  company: string;
  title: string;
  subject: string;
  at: string;
};

export type TodayPayload = {
  generated_at: string | null;
  prefs_prompt: string;
  stats: {
    scanned: number;
    matched: number;
    shown: number;
    emailed: number;
    queued: number;
    by_track: Record<string, number>;
    by_source: Record<string, number>;
  };
  jobs: JobRow[];
  emails: EmailRow[];
};
