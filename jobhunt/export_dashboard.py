"""Export scan results into web/data/today.json for the Job Assistant site."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import yaml

from jobhunt.models import ScoredJob

ROOT = Path(__file__).resolve().parents[1]


def load_prefs_prompt() -> str:
    path = ROOT / "prefs.yaml"
    if not path.exists():
        return "prefs.yaml missing"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return str(data.get("prompt") or "").strip() or path.read_text(encoding="utf-8")


def load_prefs_limits() -> dict:
    path = ROOT / "prefs.yaml"
    if not path.exists():
        return {}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def export_today(
    *,
    matched: Iterable[ScoredJob],
    scanned: int,
    emailed_rows: list[dict] | None = None,
    status_by_id: dict[str, str] | None = None,
    source_counts: dict[str, int] | None = None,
    out_path: Path | None = None,
) -> Path:
    prefs = load_prefs_limits()
    daily = prefs.get("daily") or {}
    max_show = int(daily.get("max_jobs_to_show") or 80)
    status_by_id = status_by_id or {}
    emailed_rows = emailed_rows or []
    source_counts = source_counts or {}

    scored = list(matched)
    by_track: dict[str, int] = {}
    jobs = []
    for s in scored[:max_show]:
        by_track[s.track] = by_track.get(s.track, 0) + 1
        job = s.job
        jobs.append(
            {
                "id": job.id,
                "title": job.title,
                "company": job.company,
                "location": job.location or "",
                "salary": job.salary or "",
                "track": s.track,
                "source": job.source,
                "url": job.url,
                "why": s.why,
                "status": status_by_id.get(job.id, ""),
            }
        )

    payload = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "prefs_prompt": load_prefs_prompt(),
        "stats": {
            "scanned": scanned,
            "matched": len(scored),
            "shown": len(jobs),
            "emailed": len(emailed_rows),
            "queued": sum(1 for s in status_by_id.values() if s == "queued"),
            "by_track": by_track,
            "by_source": source_counts,
        },
        "jobs": jobs,
        "emails": emailed_rows,
    }

    out = out_path or (ROOT / "web" / "data" / "today.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    out.write_text(text, encoding="utf-8")
    # Static site / GitHub Pages reads from public/
    public = ROOT / "web" / "public" / "data" / "today.json"
    public.parent.mkdir(parents=True, exist_ok=True)
    public.write_text(text, encoding="utf-8")
    prefs_src = ROOT / "prefs.yaml"
    if prefs_src.exists():
        (ROOT / "web" / "public" / "prefs.yaml").write_text(prefs_src.read_text(encoding="utf-8"), encoding="utf-8")
        (ROOT / "web" / "prefs.yaml").write_text(prefs_src.read_text(encoding="utf-8"), encoding="utf-8")
    return out

