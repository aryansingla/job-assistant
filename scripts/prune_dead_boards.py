#!/usr/bin/env python3
"""Probe Greenhouse/Lever/Ashby slugs and disable clear 404s."""
from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
BOARDS = ROOT / "boards.yaml"


def check(company: dict) -> tuple[str, dict, list[str]]:
    dead = []
    name = company.get("name", "?")
    session = requests.Session()
    session.headers["User-Agent"] = "JobHuntPrune/0.1"
    if company.get("greenhouse"):
        url = f"https://boards-api.greenhouse.io/v1/boards/{company['greenhouse']}/jobs"
        try:
            r = session.get(url, timeout=15)
            if r.status_code == 404:
                dead.append("greenhouse")
        except requests.RequestException:
            pass
    if company.get("lever"):
        url = f"https://api.lever.co/v0/postings/{company['lever']}?mode=json"
        try:
            r = session.get(url, timeout=15)
            if r.status_code == 404:
                dead.append("lever")
        except requests.RequestException:
            pass
    if company.get("ashby"):
        url = f"https://api.ashbyhq.com/posting-api/job-board/{company['ashby']}"
        try:
            r = session.get(url, timeout=15)
            if r.status_code == 404:
                dead.append("ashby")
        except requests.RequestException:
            pass
    return name, company, dead


def main() -> int:
    data = yaml.safe_load(BOARDS.read_text(encoding="utf-8")) or {}
    companies = data.get("companies") or []
    changed = 0
    # Sample prune first 400 for speed unless --all
    subset = companies if "--all" in sys.argv else companies[:400]
    with ThreadPoolExecutor(max_workers=32) as pool:
        futures = [pool.submit(check, c) for c in subset]
        for fut in as_completed(futures):
            name, company, dead = fut.result()
            for key in dead:
                if key in company:
                    print(f"disable {key} for {name}")
                    company.pop(key, None)
                    changed += 1
            if not any(company.get(k) for k in ("greenhouse", "lever", "ashby", "workday", "yc", "wellfound", "career_page")):
                company["enabled"] = False
    BOARDS.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print(f"Updated {changed} board fields")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
