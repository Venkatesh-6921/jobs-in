from datetime import date

import re

from jobs_in.sources.base import parse_feed

PATTERN = re.compile(r"^/20\d{2}/\d{2}/[a-z0-9-]+\.html$")


def feed(*entries: tuple[str, str]) -> str:
    import json

    payload = {
        "feed": {
            "entry": [
                {
                    "title": {"$t": title},
                    "link": [{"rel": "alternate", "href": url}],
                }
                for title, url in entries
            ]
        }
    }
    return json.dumps(payload)


def test_reads_title_count_link_and_date() -> None:
    payload = feed(
        (
            "NABARD Project Associate Recruitment 2026 - Apply Online for 24 Posts"
            " | Last Date 07-12-2026",
            "https://www.indgovtjobs.in/2026/11/nabard-project-associate-recruitment.html",
        )
    )
    rows, rejected = parse_feed(payload, PATTERN, "indgovtjobs", 10, require_date=True)
    assert rejected == 0
    assert len(rows) == 1
    assert rows[0].title == "NABARD Project Associate Recruitment 2026"
    assert rows[0].vacancies == 24
    assert rows[0].last_date == date(2026, 12, 7)
    assert rows[0].source == "indgovtjobs"


def test_roundup_page_is_rejected() -> None:
    """An index page is not a vacancy, even when it reads like a headline."""
    payload = feed(
        (
            "07 December 2026 Closing Govt Jobs \u2013 Notifications, Apply Online Link",
            "https://www.indgovtjobs.in/2024/02/last-date-government-jobs.html",
        )
    )
    rows, rejected = parse_feed(payload, PATTERN, "indgovtjobs", 10, require_date=True)
    assert rows == []
    assert rejected == 1


def test_undated_entry_is_rejected_when_dates_are_required() -> None:
    """The feed's real posts carry a closing date; its index pages never do."""
    payload = feed(
        (
            "Latest Railway Jobs 2026 (4784+ RRB Vacancies Open Now)",
            "https://www.indgovtjobs.in/2026/12/railway-jobs.html",
        )
    )
    rows, rejected = parse_feed(payload, PATTERN, "indgovtjobs", 10, require_date=True)
    assert rows == [] and rejected == 1


def test_undated_entry_is_kept_when_dates_are_optional() -> None:
    payload = feed(
        (
            "Some Board Recruitment 2026",
            "https://www.indgovtjobs.in/2026/12/some-board.html",
        )
    )
    rows, _ = parse_feed(payload, PATTERN, "indgovtjobs", 10)
    assert len(rows) == 1 and rows[0].last_date is None


def test_offsite_and_malformed_entries_are_skipped() -> None:
    payload = feed(
        ("Some Job 2026", "https://example.com/not-ours.html"),
        ("Another Job 2026", "https://www.indgovtjobs.in/2026/12/another-job.html"),
    )
    rows, _ = parse_feed(payload, PATTERN, "indgovtjobs", 10)
    assert [r.title for r in rows] == ["Another Job 2026"]


def test_broken_json_is_not_fatal() -> None:
    rows, rejected = parse_feed("{not json", PATTERN, "indgovtjobs", 10)
    assert rows == [] and rejected == 0


def test_limit_is_respected() -> None:
    payload = feed(
        *[
            (f"Post {i} Recruitment 2026", f"https://www.indgovtjobs.in/2026/12/post-{i}.html")
            for i in range(5)
        ]
    )
    rows, _ = parse_feed(payload, PATTERN, "indgovtjobs", 2)
    assert len(rows) == 2
