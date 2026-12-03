#!/usr/bin/env python3
"""Merge all currently-hiring YC companies into boards.yaml as yc: <slug>.

This does NOT copy an old repo. It pulls live isHiring=true companies from
YC's public Algolia index (same data as ycombinator.com/companies).
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from jobhunt.http import Http  # noqa: E402
from jobhunt.sources.yc import list_hiring_slugs  # noqa: E402


def main() -> int:
    boards_path = ROOT / "boards.yaml"
    data = yaml.safe_load(boards_path.read_text(encoding="utf-8")) or {}
    companies = data.setdefault("companies", [])
    by_name = {str(c.get("name", "")).lower(): c for c in companies}

    http = Http(delay=0.05)
    hiring = list_hiring_slugs(http, max_companies=2000)
    print(f"Hiring YC companies: {len(hiring)}")
    added = 0
    updated = 0
    for slug, name in hiring:
        key = name.lower()
        if key in by_name:
            if not by_name[key].get("yc"):
                by_name[key]["yc"] = slug
                by_name[key]["enabled"] = True
                updated += 1
            continue
        row = {"name": name, "enabled": True, "yc": slug}
        companies.append(row)
        by_name[key] = row
        added += 1

    boards_path.write_text(
        yaml.safe_dump({"companies": companies}, sort_keys=False, allow_unicode=True),
        encoding="utf-8",
    )
    print(f"boards.yaml updated: added={added} yc_field_set={updated} total={len(companies)}")
    print("Note: pipeline also scans YC live via config.scan.yc_directory=true (preferred).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
