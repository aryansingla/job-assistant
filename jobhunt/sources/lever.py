from __future__ import annotations

import re

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    resp = http.get(url)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        return []
    jobs: list[Job] = []
    for item in data:
        loc = ""
        cats = item.get("categories") or {}
        if isinstance(cats, dict):
            loc = str(cats.get("location") or "")
        desc = item.get("descriptionPlain") or item.get("description") or ""
        lists = item.get("lists") or []
        if isinstance(lists, list):
            for block in lists:
                if isinstance(block, dict):
                    desc += "\n" + str(block.get("text") or "")
        apply = item.get("hostedUrl") or item.get("applyUrl") or ""
        emails = sorted(set(EMAIL_RE.findall(desc)))[:5]
        jobs.append(
            Job(
                id=f"lever:{slug}:{item.get('id') or apply}",
                company=company,
                title=item.get("text") or "",
                url=apply,
                apply_url=apply,
                source="lever",
                location=loc,
                description=desc,
                salary=from_text(desc),
                emails=emails,
                raw={"board": slug, "lever_id": item.get("id")},
            )
        )
    return jobs
