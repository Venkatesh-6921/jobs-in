"""Indian government job listing sites.

These are the sources that actually carry closing dates, which is why they matter
more than any JSON API here. Each is about ten lines: a name, a listing URL, and
the shape of its job hrefs.
"""

from __future__ import annotations

import re

from .base import Source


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


# Adding a source is exactly this, plus one line in ALL_SOURCES below.
ALL_SOURCES: list[Source] = [
    SarkariResult(),
    FreeJobAlert(),
    GovtJobGuru(),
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
