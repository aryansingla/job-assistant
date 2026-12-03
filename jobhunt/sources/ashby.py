from __future__ import annotations

import re

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_ashby, from_text

EMAIL_RE = re.compile(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", re.I)


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{slug}?includeCompensation=true"
    resp = http.get(url)
    resp.raise_for_status()
    jobs: list[Job] = []
    for item in resp.json().get("jobs", []):
        loc = ""
        if item.get("location"):
            loc = str(item["location"])
        elif item.get("address"):
            loc = str(item["address"])
        desc = item.get("descriptionHtml") or item.get("descriptionPlain") or ""
        job_url = item.get("jobUrl") or item.get("applyUrl") or ""
        emails = sorted(set(EMAIL_RE.findall(desc)))[:5]
        jobs.append(
            Job(
                id=f"ashby:{slug}:{item.get('id') or job_url}",
                company=company,
                title=item.get("title") or "",
                url=job_url,
                apply_url=job_url,
                source="ashby",
                location=loc,
                description=desc,
                salary=from_ashby(item) or from_text(desc),
                emails=emails,
                raw={"board": slug, "ashby_id": item.get("id")},
            )
        )
    return jobs
