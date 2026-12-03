"""Wellfound (AngelList) company jobs.

Honest limits:
- Public HTML is behind Cloudflare Turnstile for many routes.
- There is no stable public “all jobs” API without login.
- Per-company pages sometimes work; boards.yaml `wellfound:` slugs are best-effort.
- Full-directory scrape is OFF by default (config scan.wellfound_directory).
"""
from __future__ import annotations

import json
import re

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    """Best-effort public Wellfound company jobs page parse (no login)."""
    headers = {"User-Agent": UA, "Accept": "text/html"}
    url = f"https://wellfound.com/company/{slug}/jobs"
    resp = http.get(url, headers=headers)
    if resp.status_code >= 400:
        resp = http.get(f"https://wellfound.com/company/{slug}", headers=headers)
        resp.raise_for_status()
    text = resp.text
    if "turnstile" in text.lower() and "job" not in text.lower()[:2000]:
        raise RuntimeError("wellfound blocked by Cloudflare Turnstile — needs manual/browser session")

    jobs: list[Job] = []
    for m in re.finditer(r'"title":"([^"\\]{5,120})".{0,200}?"slug":"([^"\\]+)"', text):
        title, job_slug = m.group(1), m.group(2)
        job_url = f"https://wellfound.com/jobs/{job_slug}"
        jobs.append(
            Job(
                id=f"wellfound:{slug}:{job_slug}",
                company=company,
                title=title.encode("utf-8").decode("unicode_escape"),
                url=job_url,
                source="wellfound",
                description="",
            )
        )
    if jobs:
        return jobs[:50]

    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if not isinstance(item, dict):
                continue
            types = item.get("@type")
            type_l = [types] if isinstance(types, str) else list(types or [])
            if not any(str(t).lower() == "jobposting" for t in type_l) and "title" not in item:
                continue
            title = item.get("title") or ""
            job_url = item.get("url") or url
            desc = item.get("description") or ""
            jobs.append(
                Job(
                    id=f"wellfound:{slug}:{title}",
                    company=company,
                    title=str(title),
                    url=str(job_url),
                    source="wellfound",
                    description=str(desc),
                    salary=from_text(str(desc)),
                )
            )
    return jobs[:50]
