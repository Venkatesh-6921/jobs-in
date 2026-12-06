"""Indian government job listing sites.

These are the sources that actually carry closing dates, which is why they matter
more than any JSON API here. Each is about ten lines: a name, a listing URL, and
the shape of its job hrefs.

One of them publishes a syndication feed, which is read instead of its HTML. That
is not a shortcut — a feed keeps working when the site restyles, and it is the
form the publisher expects a machine reader to use.
"""

from __future__ import annotations

import re

from .base import Source, parse_feed


class SarkariResult(Source):
    name = "sarkariresult"
    listing_url = "https://www.sarkariresult.com/"
    # /2026/<slug>/ plus the category folders the site uses.
    path_pattern = re.compile(
        r"^/(?:\d{4}|upsssc|railway|force|delhi|bank|ssc|upsc)/[a-z0-9-]{4,}/?$"
    )


class FreeJobAlert(Source):
    name = "freejobalert"
    listing_url = "https://www.freejobalert.com/"
    path_pattern = re.compile(r"^/articles/[a-z0-9-]{6,}$")


class GovtJobGuru(Source):
    name = "govtjobguru"
    listing_url = "https://www.govtjobguru.in/"
    path_pattern = re.compile(r"^/jobs/[a-z0-9-]{6,}/?$")


class IndGovtJobs(Source):
    """Read through the site's Blogger feed rather than its homepage.

    The homepage shows four jobs in a widget and loads the rest with JavaScript;
    the feed returns fifty full headlines in one request.
    """

    name = "indgovtjobs"
    listing_url = "https://www.indgovtjobs.in/feeds/posts/default?alt=json&max-results=50"
    path_pattern = re.compile(r"^/20\d{2}/\d{2}/[a-z0-9-]+\.html$")
    # Every real post in this feed states its closing date in the headline; the
    # roundup pages ("Latest Railway Jobs") do not. Requiring the date is the
    # cleanest available filter, and it means no detail page has to be fetched.
    require_date = True

    def fetch(self, fetcher, limit: int = 200) -> list:
        payload = fetcher.text(self.listing_url)
        if not payload:
            self.error = fetcher.last_error or "no response"
            return []
        rows, rejected = parse_feed(
            payload, self.path_pattern, self.name, limit, require_date=self.require_date
        )
        self.rejected = rejected
        return rows


# Adding a source is exactly this, plus one line in ALL_SOURCES below.
ALL_SOURCES: list[Source] = [
    SarkariResult(),
    FreeJobAlert(),
    GovtJobGuru(),
    IndGovtJobs(),
]


def source_names() -> list[str]:
    return [s.name for s in ALL_SOURCES]


def select(requested: str | None) -> list[Source]:
    """Resolve a --source value into Source objects.

    Accepts "all", or a comma-separated list of names.
    """
    if not requested or requested == "all":
        return [s for s in ALL_SOURCES if s.enabled]

    wanted = {p.strip().lower() for p in requested.split(",") if p.strip()}
    known = {s.name for s in ALL_SOURCES}
    unknown = wanted - known
    if unknown:
        raise ValueError(f"unknown source(s): {', '.join(sorted(unknown))}")
    return [s for s in ALL_SOURCES if s.name in wanted and s.enabled]
