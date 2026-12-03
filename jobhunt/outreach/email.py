from __future__ import annotations

import os
import smtplib
from email.message import EmailMessage
from typing import Optional

from jobhunt.models import ScoredJob


def gmail_config() -> tuple[str, str]:
    return (
        os.environ.get("GMAIL_ADDRESS", "").strip(),
        os.environ.get("GMAIL_APP_PASSWORD", "").strip(),
    )


def send_self_test() -> bool:
    addr, password = gmail_config()
    if not addr or not password:
        print("GMAIL_ADDRESS / GMAIL_APP_PASSWORD missing")
        return False
    msg = EmailMessage()
    msg["Subject"] = "JobHunt Gmail connected"
    msg["From"] = addr
    msg["To"] = addr
    msg.set_content("Your Gmail App Password works. Recruiter outreach can send from this account.")
    try:
        _send(msg, addr, password)
        print("Gmail self-test sent.")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"Gmail self-test failed: {exc}")
        return False


def recruiter_message(scored: ScoredJob, applicant: dict) -> tuple[str, str]:
    job = scored.job
    name = applicant.get("full_name") or "Aryan Singla"
    skills = ", ".join(scored.skill_hits[:5]) or "backend, APIs, AWS"
    subject = f"Application: {job.title} — {name}"
    body = (
        f"Hi hiring team,\n\n"
        f"I'm {name}, a Software Engineer (3+ years) focused on production backend systems, "
        f"distributed services, and cloud (Python/JS/TS, AWS, Redis, microservices).\n\n"
        f"I'm very interested in {job.title} at {job.company}. "
        f"Recent work: cut API latency ~67% with SQS/event-driven design; shipped AI recruitment workflows.\n\n"
        f"Relevant strengths: {skills}.\n\n"
        f"Role link: {job.url}\n"
        f"LinkedIn: {applicant.get('linkedin','')}\n"
        f"GitHub: {applicant.get('github','')}\n\n"
        f"Happy to share my resume and make time this week.\n\n"
        f"Thanks,\n{name}\n{applicant.get('email','')}\n{applicant.get('phone','')}\n"
    )
    return subject, body


def send_recruiter_email(
    to_email: str,
    scored: ScoredJob,
    applicant: dict,
    *,
    dry_run: bool = False,
    attach_pdf: Optional[str] = None,
) -> str:
    addr, password = gmail_config()
    subject, body = recruiter_message(scored, applicant)
    if dry_run or not addr or not password:
        print(f"[email-dry] to={to_email} subject={subject}")
        return "dry-run"
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = addr
    msg["To"] = to_email
    msg.set_content(body)
    if attach_pdf:
        from pathlib import Path

        path = Path(attach_pdf)
        if path.exists():
            msg.add_attachment(
                path.read_bytes(),
                maintype="application",
                subtype="pdf",
                filename=path.name,
            )
    _send(msg, addr, password)
    return "sent"


def _send(msg: EmailMessage, addr: str, password: str) -> None:
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
        smtp.login(addr, password)
        smtp.send_message(msg)
