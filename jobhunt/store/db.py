from __future__ import annotations

import sqlite3
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS seen (
  job_id TEXT PRIMARY KEY,
  first_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  job_id TEXT NOT NULL,
  company TEXT,
  title TEXT,
  url TEXT,
  source TEXT,
  track TEXT,
  status TEXT NOT NULL,
  detail TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_apps_job ON applications(job_id);
CREATE INDEX IF NOT EXISTS idx_apps_day ON applications(created_at);
CREATE TABLE IF NOT EXISTS emails_sent (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL,
  job_id TEXT,
  subject TEXT,
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_email_day ON emails_sent(created_at);
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.conn = sqlite3.connect(str(path))
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def is_seen(self, job_id: str) -> bool:
        row = self.conn.execute("SELECT 1 FROM seen WHERE job_id = ?", (job_id,)).fetchone()
        return row is not None

    def mark_seen(self, job_id: str) -> None:
        now = _utcnow()
        self.conn.execute(
            "INSERT OR IGNORE INTO seen(job_id, first_seen) VALUES (?, ?)",
            (job_id, now),
        )
        self.conn.commit()

    def already_applied(self, job_id: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM applications WHERE job_id = ? AND status IN ('applied','queued','emailed')",
            (job_id,),
        ).fetchone()
        return row is not None

    def log_application(
        self,
        *,
        job_id: str,
        company: str,
        title: str,
        url: str,
        source: str,
        track: str,
        status: str,
        detail: str = "",
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO applications(job_id, company, title, url, source, track, status, detail, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (job_id, company, title, url, source, track, status, detail, _utcnow()),
        )
        self.mark_seen(job_id)
        self.conn.commit()

    def log_email(self, email: str, job_id: str, subject: str) -> None:
        self.conn.execute(
            "INSERT INTO emails_sent(email, job_id, subject, created_at) VALUES (?, ?, ?, ?)",
            (email, job_id, subject, _utcnow()),
        )
        self.conn.commit()

    def count_today(self, status: Optional[str] = None) -> int:
        day = date.today().isoformat()
        if status:
            row = self.conn.execute(
                "SELECT COUNT(*) AS c FROM applications WHERE created_at LIKE ? AND status = ?",
                (f"{day}%", status),
            ).fetchone()
        else:
            row = self.conn.execute(
                "SELECT COUNT(*) AS c FROM applications WHERE created_at LIKE ? AND status IN ('applied','queued','emailed')",
                (f"{day}%",),
            ).fetchone()
        return int(row["c"] if row else 0)

    def count_emails_today(self) -> int:
        day = date.today().isoformat()
        row = self.conn.execute(
            "SELECT COUNT(*) AS c FROM emails_sent WHERE created_at LIKE ?",
            (f"{day}%",),
        ).fetchone()
        return int(row["c"] if row else 0)

    def email_already_sent(self, email: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM emails_sent WHERE lower(email) = lower(?) LIMIT 1",
            (email,),
        ).fetchone()
        return row is not None

    def scoreboard(self) -> dict[str, int]:
        day = date.today().isoformat()
        out = {"applied": 0, "queued": 0, "emailed": 0, "failed": 0, "skipped": 0}
        rows = self.conn.execute(
            "SELECT status, COUNT(*) AS c FROM applications WHERE created_at LIKE ? GROUP BY status",
            (f"{day}%",),
        ).fetchall()
        for row in rows:
            out[row["status"]] = int(row["c"])
        out["emails"] = self.count_emails_today()
        return out


def _utcnow() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
