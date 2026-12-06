"""Read a vacancy's own page to find its closing date.

This is the step that separates a job list from a job dataset. A listing page
gives you a headline; the vacancy's own page says "Last Date for Apply Online :
01/12/2026". Without it, most rows have no date, and nothing can ever expire.

Two rules keep the numbers honest:

* Sidebars and "last date reminder" widgets are removed before any text is read.
  Without that, a count from a neighbouring article leaks onto an unrelated job.
* When the page publishes a machine-readable block (schema.org JobPosting), that
  wins over any regex — it is the site stating the deadline explicitly.
"""

from __future__ import annotations

import json
import re
from datetime import date
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from .fetch import Fetcher
from .models import Job, RawJob
from .parse import clean, find_last_date, find_vacancies, parse_date, vacancies_from_headline

# Nothing here is visible to a reader, or belongs to another article.
NOISE_TAGS = ["script", "style", "noscript", "svg", "nav", "footer", "header", "form"]

# Deliberately narrow. A broad "[class*=sidebar]" rule matches the whole page
# wrapper on WordPress sites and deletes the vacancy table with it.
NOISE_SELECTORS = ["aside", "[class*=breadcrumb]", "[role=banner]", "[role=navigation]"]

BLOCKED_HOST_PARTS = (
    "sarkariresult", "freejobalert", "govtjobguru", "sarkarinaukri", "fresherslive",
    "freshersworld", "jagranjosh", "adda247", "testbook", "byjus", "vedantu",
    "facebook", "twitter", "x.com", "instagram", "youtube", "youtu.be",
    "whatsapp", "telegram", "t.me", "linkedin", "reddit", "pinterest",
    "google.", "googlesyndication", "doubleclick", "bit.ly", "tinyurl",
    "apple.com", "play.google", "amazon", "flipkart", "blogspot",
)

_STRONG_APPLY = re.compile(
    r"\b(?:apply\s*online|apply\s*now|online\s*form|apply\s*here)\b", re.IGNORECASE
)
_WEAK_APPLY = re.compile(
    r"\b(?:click\s*here|see\s*the\s*notice|official\s*(?:site|website|notification)"
    r"|notification|download\s*(?:notification|pdf)|view\s*notification)\b",
    re.IGNORECASE,
)


def page_text(html: str) -> str:
    """Visible text of a page, without scripts, menus or sidebars."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(NOISE_TAGS):
        tag.decompose()
    for selector in NOISE_SELECTORS:
        for node in soup.select(selector):
            node.decompose()
    return clean(soup.get_text(" ", strip=True))


def _iter_json_ld(node):
    """Walk a JSON-LD document, yielding every dict inside it."""
    if isinstance(node, list):
        for item in node:
            yield from _iter_json_ld(item)
    elif isinstance(node, dict):
        yield node
        for key in ("@graph", "itemListElement"):
            if key in node:
                yield from _iter_json_ld(node[key])


def job_posting(html: str) -> dict:
    """Return the schema.org JobPosting block on a page, if it publishes one."""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup.find_all("script", type="application/ld+json"):
        raw = tag.string or tag.get_text() or ""
        try:
            data = json.loads(raw)
        except ValueError:
            continue
        for node in _iter_json_ld(data):
            if node.get("@type") == "JobPosting":
                return node
    return {}


def _posting_date(value) -> date | None:
    if not value:
        return None
    return parse_date(str(value)[:10])


def _usable_employer(name: str) -> bool:
    """Reject a missing, overlong or aggregator-supplied employer name."""
    if not (2 <= len(name) <= 90):
        return False
    lowered = name.lower()
    return not any(bad in lowered for bad in ("freejobalert", "sarkari", "govtjobguru", "jobs-in"))


def _is_external(url: str, source_url: str) -> bool:
    host = urlparse(url).netloc.lower().removeprefix("www.")
    if not host or host == urlparse(source_url).netloc.lower().removeprefix("www."):
        return False
    return not any(bad in host for bad in BLOCKED_HOST_PARTS)


def extract_apply_link(html: str, source_url: str) -> tuple[str, str]:
    """Return (apply_url, pdf_url).

    A PDF is a notice, never an application form: putting one in the Apply field
    sends the reader to a file instead of a form.
    """
    soup = BeautifulSoup(html, "html.parser")
    strong: list[str] = []
    weak: list[str] = []

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href.startswith(("http://", "https://")):
            continue
        if not _is_external(href, source_url):
            continue
        if href.lower().split("?")[0].endswith((".pdf", ".doc", ".docx")):
            continue

        label = clean(anchor.get_text(" ", strip=True))
        if _STRONG_APPLY.search(label):
            strong.append(href)
        elif _WEAK_APPLY.search(label):
            weak.append(href)

    if strong:
        return strong[0], ""
    if weak:
        return weak[0], ""

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"].strip()
        if not href.startswith(("http://", "https://")):
            continue
        if not href.lower().split("?")[0].endswith(".pdf"):
            continue
        if not _is_external(href, source_url):
            continue
        return "", href

    return "", ""


def enrich(job: Job, word: RawJob, fetcher: Fetcher) -> Job:
    """Fill deadline, employer, vacancies and apply link from the job's own page."""
    url = word.url
    if not url:
        return job

    html = fetcher.text(url)
    if not html:
        return job

    posting = job_posting(html)

    if posting:
        valid = _posting_date(posting.get("validThrough"))
        if valid and job.last_date is None:
            job.last_date = valid

        employer = posting.get("hiringOrganization")
        if isinstance(employer, dict):
            employer = employer.get("name")
        employer = clean(str(employer)) if employer else ""
        if _usable_employer(employer):
            job.organization = employer

        if job.vacancies is None:
            job.vacancies = vacancies_from_headline(str(posting.get("title", "")))

    text = page_text(html)

    if job.last_date is None:
        job.last_date = find_last_date(text)
    if job.vacancies is None:
        job.vacancies = find_vacancies(text)
    if not job.description:
        job.description = text[:400]

    apply_url, pdf_url = extract_apply_link(html, url)
    if apply_url:
        job.apply_url = apply_url
    elif pdf_url:
        job.notice_url = pdf_url

    return job
