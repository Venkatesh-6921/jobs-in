import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from update_readme import BEGIN, END, render, replace_block  # noqa: E402

JOBS = [
    {
        "title": "A",
        "last_date": "2026-12-11",
        "vacancies": 40,
        "apply_url": "https://ssc.gov.in/apply",
    },
    {
        "title": "B",
        "last_date": None,
        "vacancies": None,
        "apply_url": "https://www.freejobalert.com/articles/x",
    },
]

META = {
    "generated": "2026-12-06T01:30:00+00:00",
    "closing_date_coverage_pct": 50.0,
    "duplicates_merged": 3,
    "dropped_expired": 2,
    "sources": {"sarkariresult": 0, "freejobalert": 24},
}


def test_block_reports_counts() -> None:
    block = render(JOBS, META)
    assert "**2**" in block           # total
    assert "**1** (50.0%)" in block   # dated
    assert "**1**" in block           # vacancies
    assert "**3**" in block           # merged


def test_aggregator_link_is_not_a_direct_link() -> None:
    block = render(JOBS, META)
    row = next(line for line in block.splitlines() if "direct recruiter" in line)
    assert "**1**" in row


def test_replaces_only_the_marked_region() -> None:
    text = f"before\n\n{BEGIN}\nold\n{END}\n\nafter"
    out = replace_block(text, "NEW")
    assert out == "before\n\nNEW\n\nafter"
    assert "old" not in out


def test_appends_when_markers_are_missing() -> None:
    out = replace_block("just a readme", "BLOCK")
    assert out == "just a readme\n\nBLOCK\n"


def test_per_source_counts_are_shown() -> None:
    """A silent source must be visible in the README, not only in latest.json."""
    block = render(JOBS, META)
    row = next(line for line in block.splitlines() if "Sources reached" in line)
    assert "freejobalert 24" in row
    assert "sarkariresult 0" in row
