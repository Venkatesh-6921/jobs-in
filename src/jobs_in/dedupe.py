"""Merge the same post published on two different sites.

Three aggregators describe one vacancy three different ways:

    "SIDBI 68 Grade A and B Online Form 2026"
    "SIDBI Assistant Manager Online Form 2026"
    "SIDBI Recruitment 2026 - Apply for 68 Posts"

Title hashing alone misses most of these. Comparing on the closing date, with a
title-similarity test that ignores template words, catches them without merging
two genuinely different posts.
"""

from __future__ import annotations

import re
from datetime import date

from .models import Job, normalize_title

# Words that appear in almost every government job headline. Sharing them says
# nothing about whether two rows are the same post.
GENERIC = {
    "village", "panchayat", "gram", "secretary", "post", "posts", "various",
    "bharti", "government", "govt", "india", "indian", "state", "department",
    "board", "commission", "recruitment", "notification", "form", "online",
    "apply", "application", "vacancy", "vacancies", "job", "jobs", "new",
    "latest", "total", "district", "office", "limited", "ltd", "corporation",
    "authority", "council", "society", "services", "service",
}

STOP = {"in", "for", "and", "of", "the", "to", "on", "at", "by", "with", "or", "is", "are"}

_GRADE = re.compile(r"\bgrade\s+([a-z])\b")


def _tokens(job: Job) -> set[str]:
    out: set[str] = set()
    for token in normalize_title(job.title).split():
        if token in STOP:
            continue
        if len(token) > 3 and token.endswith("s"):
            token = token[:-1]
        out.add(token)
    return out


def _grade(job: Job) -> str:
    match = _GRADE.search(normalize_title(job.title))
    return match.group(1) if match else ""


def _org_key(job: Job) -> str:
    """First meaningful word of the employer. "Exim Bank 120" -> "exim"."""
    tokens = re.findall(r"[a-z]{2,}", (job.organization or "").lower())
    return tokens[0] if tokens else ""


def _org_tokens(job: Job) -> set[str]:
    """Distinctive words in the employer's name, template words removed.

    Dropping "board", "corporation", "services" is what stops two different
    state boards sharing a first word from looking like one employer.
    """
    words = re.findall(r"[a-z]+", (job.organization or "").lower())
    return {w for w in words if w not in GENERIC and w not in STOP}


def _initials(text: str) -> str:
    """Initials of every word: "National Seeds Corporation" -> "nsc".

    Generic words are kept here on purpose. "National" carries no meaning alone,
    but the N in NSC does, and dropping it would make the acronym unmatchable.
    """
    return "".join(w[0] for w in re.findall(r"[a-z]+", (text or "").lower()))


def _same_organisation(a: Job, b: Job) -> bool:
    """True when both rows plausibly name the same employer.

    Two signals, both cheap and both narrow:

    * the same first word plus at least one other distinctive shared word —
      "Bank of Baroda" and "Bank of Baroda" yes, "National Seeds" and
      "National Sports" no;
    * one side's initials, spelled out in the other's name — "NSC" against
      "National Seeds Corporation".
    """
    key = _org_key(a)
    if key and key == _org_key(b) and len(_org_tokens(a) & _org_tokens(b)) >= 2:
        return True

    for x, y in ((a, b), (b, a)):
        initials = _initials(x.organization)
        if len(initials) < 2:
            continue
        if initials in _org_tokens(y):
            return True
        # One site names the employer; the other files the post under a blanket
        # "Government of India". Then the acronym in the headline is the only
        # place the employer survives: "NSC Trainee Recruitment" against
        # "National Seeds Corporation".
        if len(initials) >= 3 and not _org_tokens(y) and initials in _tokens(y):
            return True

    return False


def _lead(job: Job) -> str:
    for token in normalize_title(job.title).split():
        if token not in STOP and len(token) >= 3:
            return token
    return ""


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def merge(rows: list[Job], *, max_day_gap: int = 2) -> tuple[list[Job], int]:
    """Return (deduplicated rows, merged_count).

    Merge rules, in order of how much they need to be true:

    1. two or more distinctive shared words AND (strong overlap OR same count)
    2. three distinctive shared words and a quarter overlap
    3. same count AND same employer-or-leading-word, within a day
    4. strong overlap AND same employer

    "TNRD Krishnagiri ... Panchayat Secretary" and "TNRD Perambalur ..." share
    only "tnrd" once the template words are removed, so they stay separate.
    """
    kept: list[Job] = []
    merged = 0

    for job in rows:
        if job.last_date is None:
            kept.append(job)
            continue

        tokens = _tokens(job)
        grade = _grade(job)
        match: Job | None = None

        for existing in kept:
            if existing.last_date is None:
                continue

            day_gap = abs((job.last_date - existing.last_date).days)
            if day_gap > max_day_gap:
                continue

            existing_grade = _grade(existing)
            if grade and existing_grade and grade != existing_grade:
                continue

            other = _tokens(existing)
            overlap = _jaccard(tokens, other)
            shared = {t for t in (tokens & other) if t not in GENERIC and not t.isdigit()}

            same_count = (
                job.vacancies is not None
                and existing.vacancies is not None
                and job.vacancies == existing.vacancies
                and job.vacancies >= 10
            )
            same_org = _same_organisation(job, existing)
            same_lead = bool(_lead(job)) and _lead(job) == _lead(existing)

            if len(shared) >= 2 and (overlap >= 0.6 or same_count):
                match = existing
            elif len(shared) >= 3 and overlap >= 0.4:
                # Three distinctive shared words ("bank", "exim", "manager") is
                # already a strong signal. Requiring a vacancy count as well meant
                # the pair that has it and the pair that does not never merged.
                match = existing
            elif same_count and (same_org or same_lead) and day_gap <= 1:
                match = existing
            elif overlap >= 0.6 and same_org:
                match = existing

            if match is not None:
                break

        if match is None:
            kept.append(job)
            continue

        merged += 1
        # Keep the richer record: longer description, and a deadline if one side
        # has it and the other does not.
        if len(job.description) > len(match.description):
            match.description = job.description
        if match.vacancies is None and job.vacancies is not None:
            match.vacancies = job.vacancies
        if match.last_date is None and job.last_date is not None:
            match.last_date = job.last_date
        if match.organization and len(job.organization) > len(match.organization):
            if not any(c.isdigit() for c in job.organization):
                match.organization = job.organization

    return kept, merged


def sort_key(job: Job) -> tuple:
    """Soonest deadline first, undated last, then alphabetical."""
    return (job.last_date is None, job.last_date or date.max, job.title.lower())
