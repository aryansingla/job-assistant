from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text


def fetch(http: Http, company: str, page_url: str) -> list[Job]:
    resp = http.get(page_url)
    resp.raise_for_status()
    html = resp.text
    jobs: list[Job] = []

    for block in re.findall(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S | re.I):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue
        for item in _walk(data):
            if not isinstance(item, dict):
                continue
            types = item.get("@type")
            type_l = [types] if isinstance(types, str) else list(types or [])
            if not any(str(t).lower() == "jobposting" for t in type_l):
                continue
            title = item.get("title") or ""
            url = item.get("url") or page_url
            loc = ""
            job_loc = item.get("jobLocation")
            if isinstance(job_loc, dict):
                addr = job_loc.get("address") or {}
                if isinstance(addr, dict):
                    loc = ", ".join(
                        str(addr.get(k) or "")
                        for k in ("addressLocality", "addressRegion", "addressCountry")
                        if addr.get(k)
                    )
            desc = item.get("description") or ""
            jobs.append(
                Job(
                    id=f"career:{company}:{url}:{title}",
                    company=company,
                    title=str(title),
                    url=str(url),
                    source="career_page",
                    location=loc,
                    description=str(desc),
                    salary=from_text(str(desc)),
                )
            )

    if jobs:
        return jobs[:100]

    soup = BeautifulSoup(html, "lxml")
    for a in soup.select("a[href]"):
        href = a.get("href") or ""
        text = a.get_text(" ", strip=True)
        if len(text) < 8 or len(text) > 120:
            continue
        low = href.lower()
        if not any(k in low for k in ("/job", "/jobs/", "/career", "/position", "greenhouse", "lever", "ashby")):
            continue
        if not re.search(r"engineer|developer|sde|swe|backend|frontend|full.?stack", text, re.I):
            continue
        full = urljoin(page_url, href)
        jobs.append(
            Job(
                id=f"career:{company}:{full}",
                company=company,
                title=text,
                url=full,
                source="career_page",
                description="",
            )
        )
    return jobs[:80]


def _walk(node):
    if isinstance(node, list):
        for x in node:
            yield from _walk(x)
    elif isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
