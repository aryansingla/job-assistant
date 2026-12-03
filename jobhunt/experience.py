from __future__ import annotations

import re
from datetime import date
from functools import lru_cache
from pathlib import Path

import yaml

from jobhunt.models import Job

ROOT = Path(__file__).resolve().parents[1]
YEARS_RE = re.compile(
    r"(?P<a>\d+(?:\.\d+)?)\s*(?:\+|plus)?\s*(?:-|–|—|to)?\s*(?P<b>\d+(?:\.\d+)?)?\s*\+?\s*years?",
    re.I,
)


@lru_cache(maxsize=1)
def _profile() -> dict:
    path = ROOT / "profile.yaml"
    if not path.exists():
        return {"graduation": "2024-07", "experience_buffer_years": 1.5}
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def years_experience(today: date | None = None) -> float:
    today = today or date.today()
    raw = str(_profile().get("graduation") or "2024-07")
    year, month = [int(x) for x in raw.split("-")[:2]]
    start = date(year, month, 1)
    months = (today.year - start.year) * 12 + (today.month - start.month)
    return max(0.0, months / 12.0)


def max_years() -> float:
    buf = float(_profile().get("experience_buffer_years") or 1.5)
    return years_experience() + buf


def too_senior(job: Job) -> tuple[bool, str]:
    """Drop only when the posting clearly requires well above our stretch cap.

    Uses the *lower* bound of a range (e.g. 3–5 years → 3). Solo high numbers in
    long descriptions are ignored unless they appear near the title or early body.
    """
    title = job.title or ""
    desc = job.description or ""
    head = f"{title}\n{desc[:1200]}"
    cap = max_years()
    for m in YEARS_RE.finditer(head):
        a = float(m.group("a"))
        b = float(m.group("b")) if m.group("b") else a
        required = min(a, b)
        if required > cap:
            return True, f"asks {required:g}+ years (cap {cap:.1f})"
    return False, ""
