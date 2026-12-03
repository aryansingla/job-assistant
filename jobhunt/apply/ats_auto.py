from __future__ import annotations

import json
import re
from pathlib import Path

from jobhunt.apply.resume import cover_note, tailored_pdf
from jobhunt.http import Http
from jobhunt.models import ApplyResult, ScoredJob


def can_auto_apply(source: str, auto_sources: list[str]) -> bool:
    return source in auto_sources


def auto_apply(
    http: Http,
    scored: ScoredJob,
    *,
    cfg: dict,
    profile: dict,
    dry_run: bool = False,
) -> ApplyResult:
    job = scored.job
    applicant = profile.get("applicant") or {}
    pdf = tailored_pdf(cfg, scored.skill_hits, job.company, job.title)
    note = cover_note(
        applicant,
        job.title,
        job.company,
        scored.skill_hits,
        max_chars=int((cfg.get("apply") or {}).get("cover_letter_max_chars") or 1200),
    )

    if dry_run:
        return ApplyResult(
            job_id=job.id,
            status="applied",
            detail=f"dry-run would apply via {job.source} pdf={pdf.name}",
            track=scored.track,
        )

    try:
        if job.source == "greenhouse":
            detail = _apply_greenhouse(http, job, applicant, pdf, note)
        elif job.source == "lever":
            detail = _apply_lever(http, job, applicant, pdf, note)
        elif job.source == "ashby":
            detail = _apply_ashby(http, job, applicant, pdf, note)
        else:
            return ApplyResult(
                job_id=job.id,
                status="queued",
                detail="source not auto-applicable",
                track=scored.track,
            )
        return ApplyResult(job_id=job.id, status="applied", detail=detail, track=scored.track)
    except Exception as exc:  # noqa: BLE001
        return ApplyResult(job_id=job.id, status="failed", detail=str(exc)[:300], track=scored.track)


def _apply_greenhouse(http: Http, job, applicant: dict, pdf: Path, note: str) -> str:
    """Submit via Greenhouse Job Board API.
    Docs: POST https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs/{id}
    """
    board = (job.raw or {}).get("board")
    gh_id = (job.raw or {}).get("gh_id")
    if not board or not gh_id:
        m = re.search(r"greenhouse\.io/([^/]+)/jobs/(\d+)", job.url)
        if not m:
            raise RuntimeError("cannot resolve greenhouse board/job id")
        board, gh_id = m.group(1), m.group(2)
        # job-boards.greenhouse.io/<board>/jobs/<id> — board token is first path segment

    endpoint = f"https://boards-api.greenhouse.io/v1/boards/{board}/jobs/{gh_id}"
    files = {"resume": (pdf.name, pdf.read_bytes(), "application/pdf")}
    data = {
        "first_name": applicant.get("first_name") or "Aryan",
        "last_name": applicant.get("last_name") or "Singla",
        "email": applicant.get("email") or "",
        "phone": applicant.get("phone") or "",
        "location": f"{applicant.get('city', 'Noida')}, {applicant.get('country', 'India')}",
        "linkedin_url": applicant.get("linkedin") or "",
        "cover_letter_text": note,
    }
    resp = http.post(endpoint, data=data, files=files)
    if resp.status_code in (200, 201):
        return f"greenhouse ok {resp.status_code}"
    raise RuntimeError(f"greenhouse failed {resp.status_code}: {resp.text[:240]}")


def _apply_lever(http: Http, job, applicant: dict, pdf: Path, note: str) -> str:
    board = (job.raw or {}).get("board")
    lever_id = (job.raw or {}).get("lever_id")
    if not board:
        m = re.search(r"jobs\.lever\.co/([^/]+)/([^/?#]+)", job.url)
        if not m:
            raise RuntimeError("cannot resolve lever board/id")
        board, lever_id = m.group(1), m.group(2)

    endpoint = f"https://api.lever.co/v0/postings/{board}/{lever_id}/apply"
    files = {"resume": (pdf.name, pdf.read_bytes(), "application/pdf")}
    data = {
        "name": applicant.get("full_name")
        or f"{applicant.get('first_name', '')} {applicant.get('last_name', '')}".strip(),
        "email": applicant.get("email") or "",
        "phone": applicant.get("phone") or "",
        "urls[LinkedIn]": applicant.get("linkedin") or "",
        "urls[GitHub]": applicant.get("github") or "",
        "comments": note,
    }
    resp = http.post(endpoint, data=data, files=files)
    if resp.status_code in (200, 201):
        return f"lever ok {resp.status_code}"
    raise RuntimeError(f"lever failed {resp.status_code}: {resp.text[:240]}")


def _apply_ashby(http: Http, job, applicant: dict, pdf: Path, note: str) -> str:
    board = (job.raw or {}).get("board")
    ashby_id = (job.raw or {}).get("ashby_id")
    if not board:
        m = re.search(r"jobs\.ashbyhq\.com/([^/]+)", job.url)
        board = m.group(1) if m else None
    if not board or not ashby_id:
        raise RuntimeError("ashby auto-apply needs board+id")

    endpoint = f"https://api.ashbyhq.com/posting-api/job-board/{board}/application"
    files = {"resume": (pdf.name, pdf.read_bytes(), "application/pdf")}
    data = {
        "jobPostingId": str(ashby_id),
        "name": applicant.get("full_name") or "",
        "email": applicant.get("email") or "",
        "phoneNumber": applicant.get("phone") or "",
        "applicationForm": json.dumps(
            {
                "_systemfield_name": applicant.get("full_name"),
                "_systemfield_email": applicant.get("email"),
            }
        ),
        "coverLetter": note,
    }
    resp = http.post(endpoint, data=data, files=files)
    if resp.status_code in (200, 201):
        return f"ashby ok {resp.status_code}"
    raise RuntimeError(f"ashby auto-apply unavailable ({resp.status_code})")
