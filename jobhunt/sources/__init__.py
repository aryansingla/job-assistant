from __future__ import annotations

from jobhunt.http import Http
from jobhunt.models import FetchResult, Job
from jobhunt.sources import ashby, career_page, greenhouse, lever, wellfound, workday, yc


def fetch_company(http: Http, company: dict) -> FetchResult:
    name = company.get("name") or "Unknown"
    result = FetchResult()
    mapping = [
        ("greenhouse", greenhouse.fetch, company.get("greenhouse")),
        ("lever", lever.fetch, company.get("lever")),
        ("ashby", ashby.fetch, company.get("ashby")),
        ("workday", workday.fetch, company.get("workday")),
        ("yc", yc.fetch, company.get("yc")),
        ("wellfound", wellfound.fetch, company.get("wellfound")),
        ("career_page", career_page.fetch, company.get("career_page")),
    ]
    for source, fn, slug in mapping:
        if not slug:
            continue
        try:
            jobs = fn(http, name, slug)
            if jobs:
                result.ok[source] = len(jobs)
                result.jobs.extend(jobs)
            else:
                result.empty.append(source)
        except Exception as exc:  # noqa: BLE001
            result.failed[source] = str(exc)[:200]
    return result


__all__ = ["fetch_company", "Job", "FetchResult"]
