from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Optional

import yaml

from jobhunt.models import Job, ScoredJob
from jobhunt.salary import from_text, parse_floors

ROOT = Path(__file__).resolve().parents[2]


@lru_cache(maxsize=1)
def load_profile(path: str | None = None) -> dict:
    target = Path(path) if path else ROOT / "profile.yaml"
    if not target.exists():
        return {}
    return yaml.safe_load(target.read_text(encoding="utf-8")) or {}


def _compile_any(patterns: list[str]) -> Optional[re.Pattern[str]]:
    parts = [p for p in patterns if p and str(p).strip()]
    if not parts:
        return None
    return re.compile("|".join(f"(?:{p})" for p in parts), re.I)


def _term_hit(text: str, term: str) -> bool:
    term = term.strip()
    if not term:
        return False
    if " " in term:
        return term.lower() in text.lower()
    return bool(re.search(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", text, re.I))


def match_keywords(blob: str, cfg: dict) -> list[str]:
    hits: list[str] = []
    aliases = cfg.get("keyword_aliases") or {}
    for keyword in cfg.get("keywords") or []:
        name = str(keyword).strip()
        variants = [name, *list(aliases.get(name) or [])]
        if any(_term_hit(blob, v) for v in variants):
            hits.append(name)
    return hits


FOREIGN_ONLY = re.compile(
    r"\b("
    r"united states|america|americas|north america|latam|latin america|"
    r"\busa\b|\bu\.s\.a?\b|\bus\b|\bnyc\b|"
    r"san francisco|new york|seattle|austin|boston|chicago|denver|los angeles|"
    r"palo alto|mountain view|atlanta|miami|dallas|houston|portland|"
    r"united kingdom|\buk\b|\bgb\b|london|europe|european|\beu\b|\beea\b|emea|"
    r"canada|toronto|vancouver|montreal|"
    r"australia|sydney|melbourne|new zealand|"
    r"germany|berlin|netherlands|amsterdam|ireland|dublin|france|paris|"
    r"singapore|japan|tokyo|uae|dubai"
    r")\b",
    re.I,
)
NO_SPONSOR = re.compile(
    r"no visa sponsorship|without visa sponsorship|sponsorship (is )?not available|"
    r"must be (a )?us citizen|us citizens only|green card required|no sponsorship",
    re.I,
)
REMOTE = re.compile(r"\b(remote|work from home|\bwfh\b|worldwide|global remote|anywhere)\b", re.I)


def _classify_track(job: Job, cfg: dict) -> Optional[str]:
    tracks = cfg.get("tracks") or {}
    location = job.location or ""
    blob = f"{job.title}\n{location}\n{job.description}"
    loc_title = f"{location} {job.title}"

    # Hard reject: explicitly no sponsorship on a geo-locked foreign role
    if NO_SPONSOR.search(blob) and FOREIGN_ONLY.search(loc_title):
        return None

    # Track 1: India locations (highest priority for 25 LPA goal)
    india_locs = (tracks.get("india") or {}).get("locations") or []
    if any(_term_hit(f"{location} {blob[:2500]}", loc) for loc in india_locs):
        return "india"

    # Track 3: US / foreign roles — keep if sponsorship mentioned OR US role that does not ban sponsorship
    sponsor_pats = (tracks.get("us_visa") or {}).get("sponsorship_keywords") or []
    has_sponsor = any(re.search(p, blob, re.I) for p in sponsor_pats)
    usish = bool(
        re.search(
            r"\b(united states|\busa\b|\bu\.s\.a?\b|\bus\b|san francisco|new york|seattle|"
            r"austin|boston|remote[- ]?us|us[- ]?remote)\b",
            loc_title,
            re.I,
        )
    )
    if usish and not NO_SPONSOR.search(blob):
        return "us_visa"
    if has_sponsor and (FOREIGN_ONLY.search(loc_title) or REMOTE.search(blob[:1500])):
        return "us_visa"

    # Track 2: global / worldwide remote
    if REMOTE.search(location) or REMOTE.search(blob[:1500]):
        if FOREIGN_ONLY.search(location) and not re.search(
            r"\b(worldwide|global|anywhere|apac|asia|india)\b", location, re.I
        ):
            # Geo-locked foreign remote without clear US/visa path already handled above
            return None
        return "global_remote"

    if re.search(r"\b(india|bangalore|bengaluru|hyderabad|noida|pune)\b", blob, re.I):
        return "india"

    return None


def score_job(job: Job, cfg: dict | None = None) -> Optional[ScoredJob]:
    cfg = cfg or load_profile()
    title = job.title or ""
    blob = f"{title}\n{job.location}\n{job.description}"

    drop = _compile_any(list(cfg.get("role_drop") or []))
    keep = _compile_any(list(cfg.get("role_keep") or []))
    if drop and drop.search(title):
        return None
    if keep and not keep.search(title):
        return None

    hits = match_keywords(blob, cfg)
    min_hits = int(cfg.get("min_skill_hits") or 2)
    if len(hits) < min_hits:
        return None

    track = _classify_track(job, cfg)
    if not track:
        return None

    # Soft salary preference: if salary is listed and clearly below floor for track, drop
    salary_text = job.salary or from_text(job.description)
    floors = cfg.get("salary_floors") or {}
    inr, usd = parse_floors(salary_text or job.description)
    if track == "india" and inr is not None and inr < float(floors.get("inr_lpa") or 20) * 0.7:
        # Allow slightly below floor; drop only if far below
        if inr < 12:
            return None
    if track in {"global_remote", "us_visa"} and usd is not None and usd < float(floors.get("usd_yearly") or 90000) * 0.7:
        if usd < 60000:
            return None

    score = 5 + min(10, len(hits) * 2)
    if salary_text:
        score += 2
    if track == "us_visa":
        score += 1
    if track == "india":
        score += 1

    why = f"track={track}; skills={', '.join(hits[:6])}"
    if salary_text:
        why += f"; salary={salary_text}"
    return ScoredJob(job=job, score=score, why=why, track=track, skill_hits=hits)
