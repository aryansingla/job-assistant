from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Job:
    id: str
    company: str
    title: str
    url: str
    source: str
    location: str = ""
    description: str = ""
    salary: str = ""
    apply_url: str = ""
    emails: list[str] = field(default_factory=list)
    raw: dict = field(default_factory=dict)

    @property
    def apply_target(self) -> str:
        return self.apply_url or self.url


@dataclass
class ScoredJob:
    job: Job
    score: int
    why: str
    track: str  # india | global_remote | us_visa
    skill_hits: list[str] = field(default_factory=list)


@dataclass
class FetchResult:
    jobs: list[Job] = field(default_factory=list)
    ok: dict[str, int] = field(default_factory=dict)
    empty: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)


@dataclass
class ApplyResult:
    job_id: str
    status: str  # applied | queued | emailed | failed | skipped
    detail: str = ""
    track: str = ""
