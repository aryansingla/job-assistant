from __future__ import annotations

import json
import re
from urllib.parse import urlparse

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text


def fetch(http: Http, company: str, page_url: str) -> list[Job]:
    """Best-effort Workday CXS jobs API from a myworkdayjobs URL."""
    parsed = urlparse(page_url)
    host = parsed.netloc
    # e.g. https://company.wd5.myworkdayjobs.com/en-US/Careers
    parts = [p for p in parsed.path.split("/") if p]
    site = parts[-1] if parts else "Careers"
    # Try common CXS endpoint
    cxs = f"https://{host}/wday/cxs/{_tenant(host)}/{site}/jobs"
    payload = {"appliedFacets": {}, "limit": 50, "offset": 0, "searchText": ""}
    resp = http.post(cxs, json=payload, headers={"Content-Type": "application/json", "Accept": "application/json"})
    if resp.status_code >= 400:
        # Fallback: scrape job links from HTML
        return _from_html(http, company, page_url)
    data = resp.json()
    jobs: list[Job] = []
    for item in data.get("jobPostings") or []:
        title = item.get("title") or ""
        loc = ""
        locs = item.get("locationsText") or item.get("location") or ""
        if isinstance(locs, str):
            loc = locs
        path = item.get("externalPath") or ""
        url = f"https://{host}{path}" if path.startswith("/") else (path or page_url)
        jobs.append(
            Job(
                id=f"workday:{host}:{item.get('bulletFields') or path or title}",
                company=company,
                title=title,
                url=url,
                source="workday",
                location=loc,
                description=json.dumps(item)[:4000],
                salary=from_text(json.dumps(item)),
            )
        )
    return jobs


def _tenant(host: str) -> str:
    # company.wd5.myworkdayjobs.com -> company
    return host.split(".")[0]


def _from_html(http: Http, company: str, page_url: str) -> list[Job]:
    resp = http.get(page_url)
    resp.raise_for_status()
    html = resp.text
    jobs: list[Job] = []
    for m in re.finditer(r'href="([^"]+/job/[^"]+)"[^>]*>([^<]{5,120})', html, re.I):
        href, title = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()
        if href.startswith("/"):
            parsed = urlparse(page_url)
            href = f"{parsed.scheme}://{parsed.netloc}{href}"
        jobs.append(
            Job(
                id=f"workday:{href}",
                company=company,
                title=title,
                url=href,
                source="workday",
                description="",
            )
        )
    return jobs[:80]
