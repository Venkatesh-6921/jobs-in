"""Date and vacancy parsing tests.

Every string below is real, taken from Indian government job pages during the
JobDeva audit. That is the point: the parser is tested against the mess it
actually meets, not invented examples.
"""

from datetime import date

import pytest

from jobs_in.parse import (
    find_last_date,
    find_vacancies,
    is_expired,
    parse_date,
    vacancies_from_headline,
)


# --- single tokens ---------------------------------------------------------

@pytest.mark.parametrize(
    "token,expected",
    [
        ("2026-12-01", date(2026, 12, 1)),
        ("01/12/2026", date(2026, 12, 1)),
        ("24/12/2026", date(2026, 12, 24)),
        ("01-12-2026", date(2026, 12, 1)),
        ("1 Dec 2026", date(2026, 12, 1)),
        ("01 December 2026", date(2026, 12, 1)),
        ("2nd Jan 2027", date(2027, 1, 2)),
        ("15th August 2026", date(2026, 8, 15)),
    ],
)
def test_parse_date_accepts_real_shapes(token: str, expected: date) -> None:
    assert parse_date(token) == expected


@pytest.mark.parametrize(
    "token",
    ["31/02/2026", "not a date", "", "00/00/0000", "32/13/2026"],
)
def test_parse_date_rejects_impossible(token: str) -> None:
    assert parse_date(token) is None


def test_parse_date_is_day_first() -> None:
    """12/01/2026 is 12 January in India, not 1 December.

    Getting this backwards silently reports deadlines in the wrong month, which
    is worse than reporting none.
    """
    assert parse_date("12/01/2026") == date(2026, 1, 12)


# --- finding the deadline in page text -------------------------------------

def test_finds_application_window_not_fee_window() -> None:
    """A fee or correction window appears after the application date.

    The application deadline must win, or every job looks like it closes late.
    """
    text = (
        "Application Begin : 10/11/2026  "
        "Last Date for Apply Online : 01/12/2026  "
        "Pay Exam Fee Last Date : 01/12/2026  "
        "Form Correction Last Date : 05/12/2026"
    )
    assert find_last_date(text) == date(2026, 12, 1)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Last Date to Apply 24/12/2026", date(2026, 12, 24)),
        ("Closing Date for Online Registration & Payment 24/12/2026", date(2026, 12, 24)),
        ("Apply Before 01 Dec 2026", date(2026, 12, 1)),
        ("Last Date for Apply Online : 15/01/2027", date(2027, 1, 15)),
    ],
)
def test_finds_deadline_in_other_wordings(text: str, expected: date) -> None:
    assert find_last_date(text) == expected


def test_returns_none_when_no_deadline() -> None:
    assert find_last_date("Eligibility: Graduation. Salary as per norms.") is None


def test_ignores_a_bare_date_without_a_label() -> None:
    """A date on the page that is not labelled is not a deadline."""
    assert find_last_date("Exam held on 01/12/2026 at various centres") is None


# --- vacancies -------------------------------------------------------------

@pytest.mark.parametrize(
    "text,expected",
    [
        ("Vacancy Details Total : 1784 Post", 1784),
        ("Total Number of Vacancies 40", 40),
        ("Total : 365 Posts", 365),
    ],
)
def test_find_vacancies(text: str, expected: int) -> None:
    assert find_vacancies(text) == expected


@pytest.mark.parametrize(
    "title,expected",
    [
        ("KEA FDA SDA Online Form 2026 (5,431 Vacancy)", 5431),
        ("Manipur Police Constable (2698 Vacancy)", 2698),
        ("RRC NR Act Apprentice Online Form 2026 (4651 Vacancies)", 4651),
        ("BHEL 415 Engineer Trainee Online Form 2026", None),
    ],
)
def test_vacancies_from_headline(title: str, expected: int | None) -> None:
    """A headline holds exactly one job, so a parenthesised count is safe."""
    assert vacancies_from_headline(title) == expected


def test_vacancy_ignores_sidebar_counts() -> None:
    """Sidebar "last date reminder" widgets list other jobs with their counts.

    Without requiring "total", a neighbouring article's vacancy number leaks onto
    an unrelated job.
    """
    text = (
        "This page explains the exam routine. "
        "Last Date Reminder KEA FDA SDA Online Form 2026 (5,431 Vacancy) "
        "BHEL 415 Engineer and Supervisor Trainee Online Form 2026 (415 Vacancy)"
    )
    assert find_vacancies(text) is None


def test_vacancy_ignores_bare_year() -> None:
    assert find_vacancies("Total 2026") is None


def test_vacancy_ignores_words() -> None:
    assert find_vacancies("Multiple Positions available") is None


# --- expiry ----------------------------------------------------------------

def test_expired_when_deadline_passed() -> None:
    today = date(2026, 12, 5)
    assert is_expired(date(2026, 12, 1), today)
    assert not is_expired(date(2026, 12, 24), today)


def test_undated_job_expires_on_age() -> None:
    today = date(2026, 12, 5)
    assert is_expired(None, today, 30, first_seen=date(2026, 10, 1))
    assert not is_expired(None, today, 30, first_seen=date(2026, 11, 25))


def test_undated_job_without_history_is_kept() -> None:
    """First sighting of an undated job is allowed through once."""
    assert not is_expired(None, date(2026, 12, 5), 30, first_seen=None)
