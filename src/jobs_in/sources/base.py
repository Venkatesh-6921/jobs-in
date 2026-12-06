"""Base class for a source, plus the anchor parser shared by listing sites.

Every listing site in this space publishes the same thing: a page of anchors whose
text is the post name and whose href is the detail page. They differ only in URL
shape, so one parser with per-site configuration covers all of them.

Adding a source is meant to be about ten lines. That is the contributor path.
"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from ..fetch import Fetcher
from ..models import RawJob
from ..parse import headline, vacancies_from_headline

# Words that mean "this is site chrome, not a vacancy".
_CHROME = re.compile(
    r"\b(?:privacy|terms|contact|about|sitemap|login|log\s?in|sign\s?up|register"
    r"|subscribe|download\s+app|follow\s+us|whatsapp|telegram|skip\s+to\s+content"
    r"|advertise|disclaimer|cookie)\b",
    re.IGNORECASE,
)

# Exam housekeeping and non-vacancies. Same list that was measured against a
# real run: 358 rejected, 0 real jobs lost.
_JUNK = re.compile(
    r"\b(?:admit\s*card|answer\s*key|answer\s*sheet|result|merit\s*list|cut\s*-?\s*off"
    r"|score\s*-?card|hall\s*ticket|call\s*letter|syllabus|previous\s*(?:year\s*)?paper"
    r"|question\s*paper|counsell?ing|document\s*verification|typing\s*test|skill\s*test"
    r"|physical\s*(?:test|efficiency)|medical\s*test|waiting\s*list|wait\s*list"
    r"|eligible\s*list|selection\s*list|select\s*list|candidate\s*list|shortlist"
    r"|time\s*table|timetable|routine|joining\s*letter|marksheet"
    r"|provisional\s*(?:answer|result)|scorecard|dossier|final\s*schedule"
    r"|revised\s*schedule|admission|re-?registration|certificate|migration"
    r"|counsel\w*|\botr\b|scholarship|correction|edit\s*form|exam\s*date"
    r"|exam\s*city|exam\s*centre|exam\s*center"
    r"|exam\s*fees?|pay\s*mains?\s*exam|mains\s*exam\s*fee)\b",
    re.IGNORECASE,
)

# Exam registrations for a qualification, not a job. Kept separate because these
# acronyms are safe on their own but would be risky folded into _JUNK above.
_CERT_EXAMS = re.compile(
    r"\b(?:nielit\s+ccc|ccc\s+online|ccc\s+exam"
    r"|aissee|accee|jeecup|cuet|clat|nift\s+entrance)\b",
    re.IGNORECASE,
)

MIN_TITLE = 12
MAX_TITLE = 240
class Source:
    """One place jobs come from."""

    name: str = "source"
    listing_url: str = ""
    # Only hrefs whose path matches are considered job rows.
    path_pattern: re.Pattern[str] = re.compile(r".^")
    enabled: bool = True

    def __init__(self) -> None:
        # Filled by fetch(); the run report reads it.
        self.rejected = 0
        self.error = ""

    def fetch(self, fetcher: Fetcher, limit: int = 200) -> list[RawJob]:
        """Fetch this source's listing and return its rows."""
        html = fetcher.text(self.listing_url)
        if not html:
            self.error = fetcher.last_error or "no response"
            return []
        rows, rejected = parse_anchors(
            html, self.listing_url, self.path_pattern, self.name, limit
        )
        self.rejected = rejected
        return rows


def is_junk(title: str) -> bool:
    """True when the row is site chrome, an exam notice, or too short to be a job."""
    text = (title or "").strip()
    if len(text) < MIN_TITLE or len(text) > MAX_TITLE:
        return True
    if not re.search(r"[A-Za-z]", text):
        return True
    if _CHROME.search(text) or _JUNK.search(text) or _CERT_EXAMS.search(text):
        return True
    return False


def parse_anchors(
    html: str,
    base_url: str,
    path_pattern: re.Pattern[str],
    source_name: str,
    limit: int,
) -> tuple[list[RawJob], int]:
    """Collect listing anchors that match a site's job URL shape.

    Junk is rejected here, before the limit, so `limit` counts real vacancies.
    Returns (rows, rejected_count).
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    rows: list[RawJob] = []
    seen: set[str] = set()
    rejected = 0

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue

        url = urljoin(base_url, href)
        if urlparse(url).netloc.lower().removeprefix("www.") != (
            urlparse(base_url).netloc.lower().removeprefix("www.")
        ):
            continue

        if not path_pattern.search(urlparse(url).path):
            continue
        if url in seen:
            continue

        raw_title = " ".join(anchor.get_text(" ", strip=True).split())
        raw_title = re.sub(r"^(?:today|new|latest|\d+\s*days?\s*left)\s+", "", raw_title,
                           flags=re.IGNORECASE).strip(" -|")
        # Count first: the vacancy number often sits after the dash that the
        # headline trim then removes.
        count = vacancies_from_headline(raw_title)
        title = headline(raw_title)
        if is_junk(title):
            rejected += 1
            continue

        seen.add(url)
        rows.append(
            RawJob(
                title=title,
                url=url,
                source=source_name,
                vacancies=count,
            )
        )
        if len(rows) >= limit:
            break

    return rows, rejected
