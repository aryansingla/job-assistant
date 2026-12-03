"""Y Combinator Work at a Startup — full directory, not a boards.yaml copy.

Strategy:
1. Query YC's public Algolia company index for isHiring=true (~1.4k companies).
2. For each company slug, load https://www.workatastartup.com/companies/{slug}
   and read the embedded jobs list from the Inertia data-page payload.
"""
from __future__ import annotations

import base64
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from html import unescape
from typing import Iterable, Optional
from urllib.parse import quote

from jobhunt.http import Http
from jobhunt.models import Job
from jobhunt.salary import from_text

YC_COMPANIES_PAGE = "https://www.ycombinator.com/companies"
WAAS_COMPANY = "https://www.workatastartup.com/companies/{slug}"
ALGOLIA_APP_FALLBACK = "45BWZJ1SGC"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    """Fetch jobs for one WAAS company slug (used when boards.yaml has yc: slug)."""
    return _jobs_for_slug(http, slug, company_name=company)


def fetch_all_hiring(http: Http, *, max_companies: int = 2000, workers: int = 16) -> list[Job]:
    """Pull open roles across all YC companies currently marked isHiring."""
    slugs = list_hiring_slugs(http, max_companies=max_companies)
    jobs: list[Job] = []
    if not slugs:
        return jobs

    def one(item: tuple[str, str]) -> list[Job]:
        slug, name = item
        try:
            return _jobs_for_slug(http, slug, company_name=name)
        except Exception:
            return []

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(one, s) for s in slugs]
        for fut in as_completed(futs):
            jobs.extend(fut.result())
    return jobs


def list_hiring_slugs(http: Http, *, max_companies: int = 2000) -> list[tuple[str, str]]:
    app, key = _algolia_creds(http)
    out: list[tuple[str, str]] = []
    page = 0
    hits_per_page = 100
    while len(out) < max_companies:
        facet = quote('["isHiring:true"]')
        res = _algolia_search(
            http,
            app,
            key,
            params=f"query=&hitsPerPage={hits_per_page}&page={page}&facetFilters={facet}",
        )
        hits = res.get("hits") or []
        if not hits:
            break
        for h in hits:
            slug = str(h.get("slug") or "").strip()
            name = str(h.get("name") or slug).strip()
            if slug:
                out.append((slug, name))
            if len(out) >= max_companies:
                break
        page += 1
        if page >= int(res.get("nbPages") or 0):
            break
    # dedupe preserve order
    seen = set()
    uniq: list[tuple[str, str]] = []
    for slug, name in out:
        if slug in seen:
            continue
        seen.add(slug)
        uniq.append((slug, name))
    return uniq


def _algolia_creds(http: Http) -> tuple[str, str]:
    resp = http.get(YC_COMPANIES_PAGE, headers={"User-Agent": UA, "Accept": "text/html"})
    resp.raise_for_status()
    m = re.search(r"AlgoliaOpts\s*=\s*(\{.*?\});", resp.text)
    if not m:
        raise RuntimeError("YC AlgoliaOpts not found on companies page")
    opts = json.loads(m.group(1))
    return str(opts.get("app") or ALGOLIA_APP_FALLBACK), str(opts["key"])


def _algolia_search(http: Http, app: str, key: str, *, params: str) -> dict:
    url = f"https://{app}-dsn.algolia.net/1/indexes/*/queries"
    body = {"requests": [{"indexName": "YCCompany_production", "params": params}]}
    resp = http.post(
        url,
        data=json.dumps(body),
        headers={
            "X-Algolia-Application-Id": app,
            "X-Algolia-API-Key": key,
            "Content-Type": "application/json",
            "Referer": YC_COMPANIES_PAGE,
            "Origin": "https://www.ycombinator.com",
            "User-Agent": UA,
        },
    )
    resp.raise_for_status()
    results = resp.json().get("results") or [{}]
    return results[0]


def _jobs_for_slug(http: Http, slug: str, company_name: str = "") -> list[Job]:
    url = WAAS_COMPANY.format(slug=slug)
    resp = http.get(url, headers={"User-Agent": UA, "Accept": "text/html"})
    if resp.status_code == 404:
        return []
    resp.raise_for_status()
    page = _inertia_page(resp.text)
    if not page:
        return _jobs_from_html_fallback(resp.text, slug, company_name)
    props = page.get("props") or {}
    company = props.get("company") or {}
    name = company.get("name") or company_name or slug
    jobs_raw = company.get("jobs") or []
    out: list[Job] = []
    for item in jobs_raw:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "")
        loc = str(item.get("location") or "")
        jid = item.get("id") or title
        apply = (
            item.get("applyUrl")
            or item.get("url")
            or f"https://www.workatastartup.com/jobs/{jid}"
        )
        desc = " ".join(
            str(item.get(k) or "")
            for k in ("description", "jobType", "roleType", "salaryRange", "salary")
        )
        salary = str(item.get("salaryRange") or item.get("salary") or "") or from_text(desc)
        out.append(
            Job(
                id=f"yc:{slug}:{jid}",
                company=str(name),
                title=title,
                url=str(apply),
                apply_url=str(apply),
                source="yc",
                location=loc,
                description=desc or str(company.get("hiringDescriptionHtml") or "")[:5000],
                salary=salary,
                raw={"slug": slug, "yc_id": jid},
            )
        )
    return out


def _inertia_page(html: str) -> Optional[dict]:
    m = re.search(r'data-page="([^"]+)"', html)
    if not m:
        return None
    try:
        return json.loads(unescape(m.group(1)))
    except json.JSONDecodeError:
        return None


def _jobs_from_html_fallback(html: str, slug: str, company_name: str) -> list[Job]:
    jobs: list[Job] = []
    for m in re.finditer(r"/jobs/(\d+)[^\"]*\"[^>]*>([^<]{5,120})", html):
        jid, title = m.group(1), re.sub(r"\s+", " ", m.group(2)).strip()
        jobs.append(
            Job(
                id=f"yc:{slug}:{jid}",
                company=company_name or slug,
                title=title,
                url=f"https://www.workatastartup.com/jobs/{jid}",
                source="yc",
                description="",
            )
        )
    return jobs[:80]
