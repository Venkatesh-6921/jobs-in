from datetime import date

from jobs_in.dedupe import merge, sort_key
from jobs_in.models import Job


def job(title: str, org: str, vacancies: int | None, last: date = date(2026, 12, 11)) -> Job:
    return Job(title=title, organization=org, vacancies=vacancies, last_date=last)


def test_same_post_two_headlines_merges() -> None:
    rows = [
        job("DSSSB MTS Online Form 2026", "DSSSB", 1260),
        job("DSSSB Jr Engineer, MTS Apply Online", "Delhi Subordinate Services Selection Board", 1260),
    ]
    kept, merged = merge(rows)
    assert merged == 1 and len(kept) == 1


def test_merges_when_one_side_has_no_count() -> None:
    """The pair that broke: three shared distinctive words, one count missing."""
    rows = [
        job("Exim Bank 120 MT & Manager Online Form 2026", "Export-Import Bank of India", None),
        job("Exim Bank Management Trainee, Manager Online Form 2026", "Government of India", 120),
    ]
    kept, merged = merge(rows)
    assert merged == 1, "three shared words should be enough without a count"


def test_different_districts_stay_separate() -> None:
    rows = [
        job("TNRD Krishnagiri Village Panchayat Secretary Recruitment", "TNRD Krishnagiri", 62),
        job("TNRD Perambalur Village Panchayat Secretary Online Form", "Rural Development", 20),
        job("TNRD Tirunelveli Gram Panchayat Secretary Online Form", "Rural Development", 32),
    ]
    kept, merged = merge(rows)
    assert merged == 0 and len(kept) == 3


def test_different_grades_stay_separate() -> None:
    rows = [
        job("RBI Grade A Officer Online Form 2026", "RBI", 40),
        job("RBI Grade B Officer Online Form 2026", "RBI", 40),
    ]
    kept, merged = merge(rows)
    assert merged == 0 and len(kept) == 2


def test_undated_rows_never_merge() -> None:
    rows = [
        Job(title="UP Anganwadi Helper Bharti Online Form 2026", organization="UP Anganwadi"),
        Job(title="UP Anganwadi Helper Bharti Online Form 2026", organization="UP Anganwadi"),
    ]
    kept, merged = merge(rows)
    assert merged == 0


def test_sort_puts_soonest_first_and_undated_last() -> None:
    rows = [
        Job(title="C", organization="x", last_date=None),
        Job(title="A", organization="x", last_date=date(2026, 12, 20)),
        Job(title="B", organization="x", last_date=date(2026, 12, 10)),
    ]
    ordered = sorted(rows, key=sort_key)
    assert [j.title for j in ordered] == ["B", "A", "C"]
