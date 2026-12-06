from datetime import date

from jobs_in.models import Job, RawJob, from_raw, normalize_title


def test_normalize_strips_form_words_and_year() -> None:
    assert normalize_title("UPSSSC Lower PCS Online Form 2026") == "upsssc lower pcs"


def test_normalize_makes_two_sources_agree() -> None:
    """The whole point of normalising: the same post from two sites matches."""
    a = normalize_title("DSSSB MTS Online Form 2026")
    b = normalize_title("DSSSB MTS Apply Online")
    assert a == b


def test_normalize_keeps_distinguishing_words() -> None:
    """It must not over-strip: Perambalur and Tirunelveli are different jobs."""
    a = normalize_title("TNRD Perambalur Village Panchayat Secretary")
    b = normalize_title("TNRD Tirunelveli Gram Panchayat Secretary")
    assert a != b


def test_id_is_stable_across_urls_and_dates() -> None:
    """An id that changes when an aggregator changes its URL breaks every diff."""
    one = Job(title="RBI Grade A Officer", organization="RBI",
              apply_url="https://a.example/1", last_date=date(2026, 12, 24))
    two = Job(title="RBI Grade A Officer Online Form 2026", organization="RBI",
              apply_url="https://b.example/xyz", last_date=date(2026, 12, 20))
    assert one.id == two.id


def test_id_differs_for_different_posts() -> None:
    one = Job(title="RBI Grade A Officer", organization="RBI")
    two = Job(title="RBI Grade B Officer", organization="RBI")
    assert one.id != two.id


def test_to_dict_has_stable_keys() -> None:
    job = Job(title="Test", organization="Org", last_date=date(2026, 12, 1))
    keys = list(job.to_dict())
    assert keys == [
        "id", "title", "organization", "state", "state_code", "vacancies",
        "qualification", "last_date", "apply_url", "notice_url", "source",
        "first_seen", "updated", "description",
    ]


def test_missing_deadline_is_null_not_invented() -> None:
    job = Job(title="Test", organization="Org")
    assert job.to_dict()["last_date"] is None


def test_from_raw_fills_defaults() -> None:
    raw = RawJob(title="Test Job", url="https://example.invalid/1", source="demo")
    job = from_raw(raw)
    assert job.organization == "Government of India"
    assert job.state == "All India"
    assert job.source == "demo"


def test_raw_cleans_markup() -> None:
    raw = RawJob(title="<b>RBI</b>&nbsp; Grade   A", url="https://x", source="demo")
    assert raw.title == "RBI Grade A"
