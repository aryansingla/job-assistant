#!/usr/bin/env python3
"""
Pull jobs from sites that need YOUR logged-in browser (Wellfound / Naukri),
then merge them into web/data/today.json so they show on the same Job Assistant list.

This runs on YOUR Mac — not on the free website host.
You stay logged in; the script does not store your password on a server.

Usage:
  1) Log into Wellfound and/or Naukri in Chrome/Safari normally.
  2) python scripts/local_browser_jobs.py --wellfound
     python scripts/local_browser_jobs.py --naukri
  3) Refresh the Job Assistant site — jobs appear under source wellfound/naukri.

Requires: pip install playwright && playwright install chromium
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TODAY = ROOT / "web" / "data" / "today.json"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wellfound", action="store_true")
    parser.add_argument("--naukri", action="store_true")
    parser.add_argument("--headed", action="store_true", help="Show browser window")
    args = parser.parse_args()
    if not args.wellfound and not args.naukri:
        print("Pick --wellfound and/or --naukri")
        return 1

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Install Playwright first:\n  pip install playwright\n  playwright install chromium")
        return 1

    new_jobs = []
    with sync_playwright() as p:
        # Persistent profile keeps your login cookies on this machine only.
        user_dir = ROOT / "data" / "browser_profile"
        user_dir.mkdir(parents=True, exist_ok=True)
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(user_dir),
            headless=not args.headed,
            viewport={"width": 1280, "height": 900},
        )
        page = context.pages[0] if context.pages else context.new_page()

        if args.wellfound:
            print("Opening Wellfound… log in in the window if asked, then press Enter here.")
            page.goto("https://wellfound.com/jobs", wait_until="domcontentloaded", timeout=120000)
            if args.headed:
                input("After Wellfound shows job results, press Enter…")
            new_jobs.extend(_scrape_wellfound(page))

        if args.naukri:
            print("Opening Naukri… log in in the window if asked, then press Enter here.")
            page.goto(
                "https://www.naukri.com/software-engineer-jobs",
                wait_until="domcontentloaded",
                timeout=120000,
            )
            if args.headed:
                input("After Naukri shows job results, press Enter…")
            new_jobs.extend(_scrape_naukri(page))

        context.close()

    _merge(new_jobs)
    print(f"Merged {len(new_jobs)} jobs into {TODAY}")
    print("They now show on the Job Assistant website list — no manual searching.")
    return 0


def _scrape_wellfound(page) -> list[dict]:
    jobs = []
    # Best-effort selectors — Wellfound DOM changes; headed mode lets you confirm.
    cards = page.locator("a[href*='/jobs/']").all()[:40]
    seen = set()
    for a in cards:
        try:
            href = a.get_attribute("href") or ""
            title = (a.inner_text() or "").strip().split("\n")[0][:120]
            if not href or href in seen or len(title) < 6:
                continue
            seen.add(href)
            if href.startswith("/"):
                href = "https://wellfound.com" + href
            jobs.append(
                {
                    "id": f"wellfound:local:{href}",
                    "title": title,
                    "company": "Wellfound",
                    "location": "",
                    "salary": "",
                    "track": "global_remote",
                    "source": "wellfound",
                    "url": href,
                    "why": "from your logged-in Wellfound session",
                    "status": "queued",
                }
            )
        except Exception:
            continue
    print(f"Wellfound scraped: {len(jobs)}")
    return jobs


def _scrape_naukri(page) -> list[dict]:
    jobs = []
    cards = page.locator("a[href*='job-listings'], a[href*='/job-detail']").all()[:40]
    seen = set()
    for a in cards:
        try:
            href = a.get_attribute("href") or ""
            title = (a.inner_text() or "").strip().split("\n")[0][:120]
            if not href or href in seen or len(title) < 6:
                continue
            seen.add(href)
            if href.startswith("/"):
                href = "https://www.naukri.com" + href
            jobs.append(
                {
                    "id": f"naukri:local:{href}",
                    "title": title,
                    "company": "Naukri",
                    "location": "India",
                    "salary": "",
                    "track": "india",
                    "source": "naukri",
                    "url": href,
                    "why": "from your logged-in Naukri session",
                    "status": "queued",
                }
            )
        except Exception:
            continue
    print(f"Naukri scraped: {len(jobs)}")
    return jobs


def _merge(new_jobs: list[dict]) -> None:
    if TODAY.exists():
        data = json.loads(TODAY.read_text(encoding="utf-8"))
    else:
        data = {
            "generated_at": None,
            "prefs_prompt": "",
            "stats": {
                "scanned": 0,
                "matched": 0,
                "shown": 0,
                "emailed": 0,
                "queued": 0,
                "by_track": {},
                "by_source": {},
            },
            "jobs": [],
            "emails": [],
        }
    existing_ids = {j.get("id") for j in data.get("jobs") or []}
    added = 0
    for job in new_jobs:
        if job["id"] in existing_ids:
            continue
        data.setdefault("jobs", []).insert(0, job)
        added += 1
        src = job["source"]
        data["stats"].setdefault("by_source", {})
        data["stats"]["by_source"][src] = data["stats"]["by_source"].get(src, 0) + 1
        tr = job["track"]
        data["stats"].setdefault("by_track", {})
        data["stats"]["by_track"][tr] = data["stats"]["by_track"].get(tr, 0) + 1
    data["stats"]["shown"] = len(data.get("jobs") or [])
    data["stats"]["matched"] = max(int(data["stats"].get("matched") or 0), data["stats"]["shown"])
    data["generated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    TODAY.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Added {added} new jobs")


if __name__ == "__main__":
    raise SystemExit(main())
