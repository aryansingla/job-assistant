from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Optional

import yaml
from dotenv import load_dotenv

from jobhunt.apply.ats_auto import auto_apply, can_auto_apply
from jobhunt.apply.resume import ensure_master_pdf, tailored_pdf
from jobhunt.experience import max_years, too_senior, years_experience
from jobhunt.http import Http
from jobhunt.match.score import load_profile, score_job
from jobhunt.models import ScoredJob
from jobhunt.notify.telegram import send_apply_pack, send_digest
from jobhunt.outreach.email import send_recruiter_email
from jobhunt.export_dashboard import export_today
from jobhunt.sources import fetch_company
from jobhunt.sources import yc as yc_source
from jobhunt.store.db import Store
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]


def load_config() -> dict:
    path = ROOT / "config.yaml"
    cfg = yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}
    # Env overrides for caps / dry-run
    limits = cfg.setdefault("limits", {})
    if os.environ.get("DAILY_APPLY_CAP"):
        limits["daily_apply_cap"] = int(os.environ["DAILY_APPLY_CAP"])
    if os.environ.get("DAILY_EMAIL_CAP"):
        limits["daily_email_cap"] = int(os.environ["DAILY_EMAIL_CAP"])
    return cfg


def load_boards(path: Path) -> list[dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return [c for c in data.get("companies", []) if c.get("enabled", True)]


def run_scan(
    *,
    dry_run: bool = False,
    bootstrap: bool = False,
    boards_path: Optional[Path] = None,
) -> int:
    load_dotenv(ROOT / ".env")
    if dry_run:
        os.environ["DRY_RUN"] = "1"

    cfg = load_config()
    profile = load_profile()
    boards_file = boards_path or ROOT / cfg.get("paths", {}).get("boards", "boards.yaml")
    companies = load_boards(boards_file)
    if not companies:
        print(f"No companies in {boards_file}")
        return 1

    db_path = ROOT / cfg.get("paths", {}).get("db", "data/jobs.db")
    store = Store(db_path)

    try:
        ensure_master_pdf(cfg)
    except FileNotFoundError as exc:
        print(f"Warning: {exc}")

    limits = cfg.get("limits") or {}
    apply_cap = int(limits.get("daily_apply_cap") or 40)
    email_cap = int(limits.get("daily_email_cap") or 8)
    queue_cap = int(limits.get("daily_telegram_queue_cap") or 20)
    min_score = int(limits.get("min_match_score") or 8)
    auto_sources = list((cfg.get("apply") or {}).get("auto_sources") or ["greenhouse", "lever", "ashby"])

    workers = int(os.environ.get("SCAN_WORKERS") or (cfg.get("scan") or {}).get("workers") or 32)
    scan_cfg = cfg.get("scan") or {}
    print(f"Experience: {years_experience():.1f} yrs (cap {max_years():.1f})")
    print(f"Companies: {len(companies)} | workers={workers} | apply_cap={apply_cap} email_cap={email_cap}")
    print(f"Mode: {'bootstrap' if bootstrap else ('dry-run' if dry_run else 'live')}")
    print(
        f"Directories: yc={scan_cfg.get('yc_directory', True)} "
        f"wellfound={scan_cfg.get('wellfound_directory', False)} "
        f"naukri={scan_cfg.get('naukri', False)} (naukri never auto-scraped)"
    )
    print()

    matched: list[ScoredJob] = []
    scanned = 0
    skipped_exp = 0
    skipped_role = 0
    source_counts: dict[str, int] = {}

    def _ingest(job) -> None:
        nonlocal scanned, skipped_exp, skipped_role
        scanned += 1
        source_counts[job.source] = source_counts.get(job.source, 0) + 1
        senior, _ = too_senior(job)
        if senior:
            skipped_exp += 1
            return
        scored = score_job(job, profile)
        if not scored or scored.score < min_score:
            skipped_role += 1
            return
        matched.append(scored)

    # 1) Live YC Work-at-a-Startup directory (independent of boards.yaml)
    if scan_cfg.get("yc_directory", True):
        http_yc = Http(delay=float(scan_cfg.get("http_delay") or 0.15))
        try:
            print("YC directory: listing hiring companies via Algolia…")
            yc_jobs = yc_source.fetch_all_hiring(
                http_yc,
                max_companies=int(scan_cfg.get("yc_max_companies") or 1600),
                workers=int(scan_cfg.get("yc_workers") or 20),
            )
            print(f"YC directory: fetched {len(yc_jobs)} open roles")
            for job in yc_jobs:
                _ingest(job)
        except Exception as exc:  # noqa: BLE001
            print(f"YC directory failed: {exc}")

    # 2) ATS boards from boards.yaml (Greenhouse / Lever / Ashby / …)
    for company, fetched in _fetch_all(companies, workers):
        for job in fetched.jobs:
            _ingest(job)

    # Prefer higher scores, diversify tracks a bit
    matched.sort(key=lambda s: (-s.score, s.job.company, s.job.title))
    print(f"Listings scanned={scanned} matched={len(matched)} skip_exp={skipped_exp} skip_role={skipped_role}")
    if source_counts:
        print("By source: " + ", ".join(f"{k}={v}" for k, v in sorted(source_counts.items(), key=lambda x: -x[1])))

    status_by_id: dict[str, str] = {}
    emailed_rows: list[dict] = []

    # Always publish matched jobs to the website — this is the product.
    dash = export_today(
        matched=matched,
        scanned=scanned,
        emailed_rows=[],
        status_by_id={},
        source_counts=source_counts,
    )
    print(f"Dashboard exported: {dash} ({len(matched)} matched jobs)")

    if bootstrap:
        for s in matched:
            store.mark_seen(s.job.id)
        print(f"Bootstrapped {len(matched)} matches as seen (no applies).")
        store.close()
        return 0

    applied = 0
    queued = 0
    emailed = 0
    failed = 0
    samples: list[ScoredJob] = []

    today_apps = store.count_today()
    today_emails = store.count_emails_today()
    remaining_apply = max(0, apply_cap - today_apps)
    remaining_email = max(0, email_cap - today_emails)
    remaining_queue = queue_cap

    http = Http(delay=float((cfg.get("scan") or {}).get("http_delay") or 0.15))

    for scored in matched:
        job = scored.job
        if store.is_seen(job.id) or store.already_applied(job.id):
            continue
        samples.append(scored)

        # Recruiter email first if we have a fresh address and budget
        sent_email = False
        if remaining_email > 0 and job.emails:
            for addr in job.emails:
                if store.email_already_sent(addr):
                    continue
                if _looks_generic(addr):
                    continue
                try:
                    pdf = tailored_pdf(cfg, scored.skill_hits, job.company, job.title)
                    detail = send_recruiter_email(
                        addr,
                        scored,
                        profile.get("applicant") or {},
                        dry_run=dry_run,
                        attach_pdf=str(pdf),
                    )
                    store.log_email(addr, job.id, f"Application: {job.title}")
                    store.log_application(
                        job_id=job.id,
                        company=job.company,
                        title=job.title,
                        url=job.url,
                        source=job.source,
                        track=scored.track,
                        status="emailed",
                        detail=detail,
                    )
                    emailed += 1
                    remaining_email -= 1
                    sent_email = True
                    status_by_id[job.id] = "emailed"
                    emailed_rows.append(
                        {
                            "to": addr,
                            "company": job.company,
                            "title": job.title,
                            "subject": f"Application: {job.title} — Aryan Singla",
                            "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        }
                    )
                    break
                except Exception as exc:  # noqa: BLE001
                    print(f"  ! email failed {addr}: {exc}")

        if sent_email:
            continue

        # Auto-apply on supported ATS
        if remaining_apply > 0 and can_auto_apply(job.source, auto_sources):
            result = auto_apply(http, scored, cfg=cfg, profile=profile, dry_run=dry_run)
            if result.status == "applied":
                store.log_application(
                    job_id=job.id,
                    company=job.company,
                    title=job.title,
                    url=job.url,
                    source=job.source,
                    track=scored.track,
                    status="applied",
                    detail=result.detail,
                )
                applied += 1
                remaining_apply -= 1
                status_by_id[job.id] = "applied"
                print(f"  applied [{scored.track}] {job.company} | {job.title}")
                continue
            if result.status == "failed":
                # Fall through to Telegram queue
                failed += 1
                print(f"  ! apply failed [{job.source}] {job.company}: {result.detail}")

        # Telegram / website queue — job is already on the site; this nudges you
        if remaining_queue > 0:
            pdf = tailored_pdf(cfg, scored.skill_hits, job.company, job.title)
            if not dry_run:
                send_apply_pack(scored, pdf.name)
            else:
                print(f"  [queue-dry] [{scored.track}] {job.company} | {job.title} | {job.url}")
            store.log_application(
                job_id=job.id,
                company=job.company,
                title=job.title,
                url=job.url,
                source=job.source,
                track=scored.track,
                status="queued",
                detail=f"telegram pack pdf={pdf.name}",
            )
            queued += 1
            remaining_queue -= 1
            status_by_id[job.id] = "queued"
            continue

        # Caps reached — stop processing new actions but mark nothing else
        if remaining_apply <= 0 and remaining_queue <= 0 and remaining_email <= 0:
            break

    # Refresh dashboard with email/apply statuses
    export_today(
        matched=matched,
        scanned=scanned,
        emailed_rows=emailed_rows,
        status_by_id=status_by_id,
        source_counts=source_counts,
    )

    stats = store.scoreboard()
    # Merge this-run counters for digest clarity when dry-run already logged
    stats = {
        "applied": stats.get("applied", 0),
        "queued": stats.get("queued", 0),
        "emailed": stats.get("emailed", 0),
        "failed": stats.get("failed", 0) + failed,
        "emails": stats.get("emails", 0),
    }
    print()
    print(
        f"Done. this_run applied={applied} queued={queued} emailed={emailed} failed={failed} "
        f"| today {stats}"
    )
    try:
        send_digest(stats, samples[:8])
    except Exception as exc:  # noqa: BLE001
        print(f"Digest send failed: {exc}")

    store.close()
    return 0


def _looks_generic(email: str) -> bool:
    low = email.lower()
    return any(
        x in low
        for x in (
            "example.com",
            "noreply",
            "no-reply",
            "donotreply",
            "privacy@",
            "support@",
            "careers@",
            "jobs@",
            "hr@",
            "accessibility@",
            "accommodations@",
            "accommodations-ext@",
            "candidate_",
            "recruiting@",
            "talent@",
            "notifications@",
            "mailer-daemon",
        )
    )


def _fetch_all(companies: list[dict], workers: int, batch: int = 200):
    local = threading.local()

    def fetch(company: dict):
        http = getattr(local, "http", None)
        if http is None:
            http = local.http = Http()
        return fetch_company(http, company)

    with ThreadPoolExecutor(max_workers=workers) as pool:
        for i in range(0, len(companies), batch):
            chunk = companies[i : i + batch]
            yield from zip(chunk, pool.map(fetch, chunk))
