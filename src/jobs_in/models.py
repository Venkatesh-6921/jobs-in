"""The data contract.

Everything in this project flows through two dataclasses. `RawJob` is what a
source returns — incomplete and untrusted. `Job` is what ships in the dataset —
normalised, deduplicated and dated.

Keeping them separate is deliberate: a source that returns garbage cannot corrupt
the published data, because it never touches `Job` directly.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass, field
from datetime import date


# ---------------------------------------------------------------------------
# Raw: what a source hands back
# ---------------------------------------------------------------------------


@dataclass
class RawJob:
    """One listing row, as found. Not yet trusted."""

    title: str
    url: str
    source: str
    organization: str = ""
    state: str = ""
    last_date: date | None = None
    vacancies: int | None = None
    qualification: str = ""
    description: str = ""

    def __post_init__(self) -> None:
        self.title = _clean(self.title)
        self.organization = _clean(self.organization)
        self.state = _clean(self.state)
        self.qualification = _clean(self.qualification)


# ---------------------------------------------------------------------------
# Final: what ships
# ---------------------------------------------------------------------------


@dataclass
class Job:
    """One live vacancy, ready to publish."""

    title: str
    organization: str
    state: str = "All India"
    state_code: str = ""
    vacancies: int | None = None
    qualification: str = ""
    last_date: date | None = None
    apply_url: str = ""
    notice_url: str = ""
    source: str = ""
    first_seen: date | None = None
    updated: date | None = None
    description: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        """Stable id, so consumers can tell a job apart across daily refreshes.

        Built from the normalised title and organisation only — not the URL and
        not the date. Aggregators change their URLs, and an id that moves would
        make every downstream diff useless.
        """
        basis = f"{normalize_title(self.title)}|{_slug(self.organization)}"
        return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:12]

    def to_dict(self) -> dict:
        """The published shape. Field order is stable on purpose."""
        return {
            "id": self.id,
            "title": self.title,
            "organization": self.organization,
            "state": self.state,
            "state_code": self.state_code,
            "vacancies": self.vacancies,
            "qualification": self.qualification,
            "last_date": self.last_date.isoformat() if self.last_date else None,
            "apply_url": self.apply_url,
            "notice_url": self.notice_url,
            "source": self.source,
            "first_seen": self.first_seen.isoformat() if self.first_seen else None,
            "updated": self.updated.isoformat() if self.updated else None,
            "description": self.description,
        }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_WS = re.compile(r"\s+")
_NON_ALNUM = re.compile(r"[^a-z0-9 ]+")

# Words that appear in almost every Indian job headline. Removing them is what
# lets the same post from two sites hash to the same id.
_NOISE = {
    "recruitment", "online", "form", "notification", "vacancy", "vacancies",
    "apply", "application", "post", "posts", "various", "total", "new",
    "latest", "bharti", "job", "jobs", "hiring", "2024", "2025", "2026",
    "2027", "2028",
}


def _clean(value: str | None) -> str:
    if not value:
        return ""
    import html

    text = html.unescape(str(value))
    text = re.sub(r"<[^>]+>", " ", text)
    return _WS.sub(" ", text).strip()


def _slug(value: str) -> str:
    return _NON_ALNUM.sub(" ", (value or "").lower()).strip()


def normalize_title(title: str) -> str:
    """Strip decoration so the same post matches across sources.

    "DSSSB MTS Online Form 2026" and "DSSSB MTS Apply Online" both become
    "dsssb mts", which is what makes cross-source deduplication possible.
    """
    text = _slug(title)
    words = [w for w in text.split() if w and w not in _NOISE]
    return " ".join(words)


def as_json(job: Job) -> str:
    """Single-line JSON, for writing a JSONL stream."""
    import json

    return json.dumps(job.to_dict(), ensure_ascii=False)


def from_raw(raw: RawJob, *, first_seen: date | None = None,
             updated: date | None = None) -> Job:
    """Promote a RawJob into the published shape."""
    return Job(
        title=raw.title,
        organization=raw.organization or "Government of India",
        state=raw.state or "All India",
        vacancies=raw.vacancies,
        qualification=raw.qualification,
        last_date=raw.last_date,
        apply_url=raw.url,
        notice_url=raw.url,
        source=raw.source,
        first_seen=first_seen,
        updated=updated,
        description=raw.description,
    )


def to_dict_without_extra(job: Job) -> dict:
    """asdict minus internal bookkeeping, for debugging."""
    d = asdict(job)
    d.pop("extra", None)
    return d
