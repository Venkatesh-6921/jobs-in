"""Date and vacancy parsing.

Indian job pages write the same deadline a dozen ways, and half of them are
ambiguous. The rule here: when a value cannot be read with confidence, return
None and let the record publish "no closing date" — never guess. A wrong date is
worse than a missing one, because a consumer will trust it.
"""

from __future__ import annotations

import re
from datetime import date

MONTHS = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

# A token that looks like a date. Kept narrow: adding shapes that are not really
# dates is how scrapers end up reporting impossible deadlines.
_DATE = (
    r"(?:\d{4}-\d{1,2}-\d{1,2}"          # 2026-12-01
    r"|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}"     # 01/12/2026, 01-12-2026
    r"|\d{1,2}(?:st|nd|rd|th)?\s+[A-Za-z]{3,9},?\s+\d{4})"  # 1 Dec 2026
)

# Ordered most-specific first. A generic "last date" elsewhere on the page
# (a fee-payment or correction window) must not win over the application window.
_PATTERNS = [
    r"last\s*date\s*(?:for|of|to)?\s*(?:apply(?:ing)?\s*(?:online)?|online\s*apply"
    r"|application|registration|submission)?[^0-9]{0,30}(" + _DATE + r")",
    r"apply\s*(?:online\s*)?(?:before|by|till|upto|on\s*or\s*before)[^0-9]{0,30}(" + _DATE + r")",
    r"closing\s*date[^0-9]{0,40}(" + _DATE + r")",
    r"application\s*(?:end|last)\s*date[^0-9]{0,40}(" + _DATE + r")",
    r"registration\s*(?:last\s*date|closes?)[^0-9]{0,40}(" + _DATE + r")",
    r"last\s*date[^0-9]{0,40}(" + _DATE + r")",
]

# A four-digit number that looks like a year is not a vacancy count.
_YEAR_LIKE = {2020, 2021, 2022, 2023, 2024, 2025, 2026, 2027, 2028, 2029, 2030}

_VACANCIES = [
    r"vacancy\s*details?\s*(?:total)?\s*[:\-]?\s*([\d,]{1,7})\s*(?:posts?|vacanc(?:y|ies))?",
    r"total\s*(?:number\s*)?(?:of\s*)?(?:posts?|vacanc(?:y|ies)|positions?)\s*[:\-]?\s*([\d,]{1,7})\b",
    r"total\s*[:\-]?\s*([\d,]{1,7})\s*(?:posts?|vacanc(?:y|ies)|positions?)",
    r"([\d,]{1,7})\s*(?:posts?|vacanc(?:y|ies))\s*(?:are|is)\s*(?:available|notified)",
]

# A parenthesised count in a headline: "(5,431 Vacancy)", "(2698 Vacancies)".
# This is unambiguous enough to trust, and it is the most common shape on
# aggregator listing pages — without it, most rows lose their count.
_PAREN_VACANCY = r"\(\s*([\d,]{2,7})\s*(?:posts?|vacanc(?:y|ies))\s*\)"

# The same count, written out in prose: "Apply Online for 24 Posts",
# "Apply Online 200 Posts", "Recruitment of 1393 Posts". Up to four words may sit
# between the number and the noun, so "15 Nurse & Scientific Officer Posts" reads
# as 15. A year in the headline cannot be mistaken for the count, because the
# value is checked against _YEAR_LIKE afterwards.
_BARE_VACANCY = (
    r"\b([\d,]{2,7})\s+(?:[A-Za-z&.\-]+\s+){0,4}(?:posts?|vacanc(?:y|ies))\b"
)

_WS = re.compile(r"\s+")
_TAGS = re.compile(r"<[^>]+>")


def clean(text: str | None) -> str:
    """Collapse whitespace and drop markup."""
    if not text:
        return ""
    import html

    out = html.unescape(str(text))
    out = _TAGS.sub(" ", out)
    return _WS.sub(" ", out).strip()


# An anchor that wraps a headline and the first lines of the article beside it
# comes back as one long string. The dash is where the headline stops.
_DASH = re.compile(r"\s+[–—]\s+|\s+-\s+")
_BAR = re.compile(r"\s+[|•·]\s+")
MAX_HEADLINE = 120


def headline(text: str | None) -> str:
    """Pull a vacancy headline out of an anchor that also captured a snippet.

    "NSC Trainee Recruitment 2026-27 – Apply Online for 177 MT & Trainee ...
    Graduate degree ..." becomes "NSC Trainee Recruitment 2026-27".

    Only cuts when the part before the separator is long enough to stand alone,
    so "Bihar: 10th Pass Jobs" is left intact.
    """
    out = clean(text)
    if not out:
        return ""

    for pattern in (_DASH, _BAR):
        match = pattern.search(out)
        if match and match.start() >= 20:
            out = out[: match.start()].strip()
            break

    if len(out) > MAX_HEADLINE:
        cut = out[:MAX_HEADLINE].rsplit(" ", 1)[0].rstrip(" ,-–—")
        out = f"{cut}…"

    return out


def _safe_date(year: int, month: int, day: int) -> date | None:
    if not (2000 <= year <= 2100):
        return None
    try:
        return date(year, month, day)
    except ValueError:
        return None


def parse_date(token: str) -> date | None:
    """Parse one date token. Returns None rather than a plausible-looking guess."""
    if not token:
        return None
    token = token.strip().rstrip(",")
    token = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", token, flags=re.IGNORECASE)

    m = re.fullmatch(r"(\d{4})-(\d{1,2})-(\d{1,2})", token)
    if m:
        return _safe_date(int(m.group(1)), int(m.group(2)), int(m.group(3)))

    # Day-first, the Indian convention. 12/01/2026 is 12 January, not 1 December.
    m = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})", token)
    if m:
        day, month, year = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if year < 100:
            year += 2000 if year < 70 else 1900
        return _safe_date(year, month, day)

    m = re.fullmatch(r"(\d{1,2})\s+([A-Za-z]{3,9})\s+(\d{4})", token)
    if m:
        month = MONTHS.get(m.group(2).lower())
        if month:
            return _safe_date(int(m.group(3)), month, int(m.group(1)))

    return None


def find_last_date(text: str) -> date | None:
    """Find the application closing date in a block of page text."""
    if not text:
        return None
    haystack = clean(text)
    for pattern in _PATTERNS:
        for match in re.finditer(pattern, haystack, flags=re.IGNORECASE):
            parsed = parse_date(match.group(1))
            if parsed:
                return parsed
    return None


def find_vacancies(text: str) -> int | None:
    """Find a stated vacancy total in page text.

    Only accepts an explicit total ("Vacancy Details Total : 1784"). Requiring
    that word is what keeps a neighbouring article's count out of an unrelated
    record — sidebar "last date reminder" widgets are full of other jobs' counts.
    """
    if not text:
        return None
    haystack = clean(text)
    for pattern in _VACANCIES:
        for match in re.finditer(pattern, haystack, flags=re.IGNORECASE):
            digits = match.group(1).replace(",", "")
            if not digits.isdigit():
                continue
            value = int(digits)
            if value in _YEAR_LIKE:
                continue
            if 1 <= value <= 500_000:
                return value
    return None


def vacancies_from_headline(title: str) -> int | None:
    """Read a count out of a listing headline: "(5,431 Vacancy)" or "for 24 Posts".

    Separate from `find_vacancies` on purpose. A headline has exactly one job in
    it, so a count in the title cannot belong to a neighbouring article the way a
    number in a page body can.
    """
    if not title:
        return None
    text = clean(title)

    for pattern in (_PAREN_VACANCY, _BARE_VACANCY):
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if not match:
            continue
        digits = match.group(1).replace(",", "")
        if not digits.isdigit():
            continue
        value = int(digits)
        if value in _YEAR_LIKE or not (1 <= value <= 500_000):
            continue
        return value

    return None


def is_expired(last_date: date | None, today: date, max_age_days: int = 30,
               first_seen: date | None = None) -> bool:
    """True when a job should not be published.

    A closing date in the past is decisive. With no date, fall back to how long
    the row has been visible, so undated jobs cannot live forever.
    """
    if last_date is not None and last_date < today:
        return True
    if last_date is None and first_seen is not None:
        return (today - first_seen).days > max_age_days
    return False
