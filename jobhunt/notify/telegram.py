from __future__ import annotations

import os
import time
from typing import Iterable

import requests

from jobhunt.models import ScoredJob


def telegram_config() -> tuple[str, str, bool]:
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    dry = os.environ.get("DRY_RUN", "").strip().lower() in {"1", "true", "yes"}
    return token, chat_id, dry


def send_text(text: str, *, dry_run: bool | None = None) -> bool:
    token, chat_id, env_dry = telegram_config()
    dry = env_dry if dry_run is None else dry_run
    if dry or not token or not chat_id:
        print(f"[telegram-dry] {text[:500]}")
        return True
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    for attempt in range(4):
        resp = requests.post(url, json=payload, timeout=20)
        if resp.status_code == 429 and attempt < 3:
            try:
                wait = int(resp.json().get("parameters", {}).get("retry_after", 5))
            except (ValueError, TypeError):
                wait = 5
            time.sleep(min(wait, 60) + 1)
            continue
        resp.raise_for_status()
        time.sleep(0.35)
        return True
    return False


def send_test() -> bool:
    token, chat_id, _ = telegram_config()
    if not token or not chat_id:
        print("TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID missing")
        return False
    ok = send_text("✅ JobHunt connected. Digests and apply packs will arrive here.", dry_run=False)
    print("Telegram test sent." if ok else "Telegram test failed.")
    return ok


def apply_pack(scored: ScoredJob, pdf_name: str = "") -> str:
    job = scored.job
    return (
        f"<b>APPLY PACK · {_esc(scored.track)}</b>\n"
        f"<b>{_esc(job.title)}</b>\n"
        f"{_esc(job.company)} · {_esc(job.source)}\n"
        f"{_esc(job.location or 'Location n/a')}\n"
        f"Salary: {_esc(job.salary or 'not listed')}\n"
        f"{_esc(scored.why)}\n"
        f"Resume: {_esc(pdf_name or 'master PDF')}\n"
        f'<a href="{_esc(job.url)}">Open & apply</a>'
    )


def send_apply_pack(scored: ScoredJob, pdf_name: str = "") -> None:
    send_text(apply_pack(scored, pdf_name))


def send_digest(stats: dict, samples: Iterable[ScoredJob] | None = None) -> None:
    lines = [
        "<b>JobHunt daily scoreboard</b>",
        f"applied={stats.get('applied', 0)} queued={stats.get('queued', 0)} "
        f"emailed={stats.get('emailed', 0)} failed={stats.get('failed', 0)} "
        f"emails={stats.get('emails', 0)}",
    ]
    if samples:
        lines.append("")
        lines.append("<b>Top matches</b>")
        for s in list(samples)[:8]:
            lines.append(f"• [{_esc(s.track)}] {_esc(s.job.company)} — {_esc(s.job.title)}")
    send_text("\n".join(lines))


def _esc(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
