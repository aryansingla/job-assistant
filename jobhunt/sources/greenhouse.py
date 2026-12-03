from __future__ import annotations

import re

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true"
    resp = http.get(url)
    resp.raise_for_status()
    jobs: list[Job] = []
    for item in resp.json().get("jobs", []):
        loc_parts = []
        for loc in item.get("offices") or []:
            if isinstance(loc, dict) and loc.get("name"):
                loc_parts.append(str(loc["name"]))
        if item.get("location") and isinstance(item["location"], dict):
            loc_parts.append(str(item["location"].get("name") or ""))
        location = ", ".join(p for p in loc_parts if p)
        desc = item.get("content") or ""
        absolute = item.get("absolute_url") or ""
        job_id = item.get("id")
        emails = sorted(set(EMAIL_RE.findall(desc)))[:5]
        jobs.append(
            Job(
                id=f"greenhouse:{slug}:{job_id}",
                company=company,
                title=item.get("title") or "",
                url=absolute,
                apply_url=absolute,
                source="greenhouse",
                location=location,
                description=desc,
                salary=from_text(desc),
                emails=emails,
                raw={"board": slug, "gh_id": job_id},
            )
        )
    return jobs
