"""Naukri.com — intentionally not scraped.

Naukri job search sits behind login / anti-bot controls and their terms disallow
unattended scraping. This module exists so the product surface is honest:

- Do NOT enable config.scan.naukri expecting auto-apply volume.
- Use Telegram apply packs + your own Naukri session for India volume.
- Prefer company career pages / Greenhouse / Lever / Ashby mirrors of the same roles.
"""
from __future__ import annotations

from jobhunt.http import Http
from jobhunt.models import Job


def fetch(http: Http, company: str, slug: str) -> list[Job]:
    raise RuntimeError(
        "Naukri is not scraped by JobHunt (login + ToS). "
        "Apply manually from Telegram shortlists or use ATS career links."
    )


def fetch_directory(http: Http) -> list[Job]:
    return fetch(http, "naukri", "naukri")
