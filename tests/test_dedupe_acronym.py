from datetime import date

from jobs_in.dedupe import _same_organisation, merge
from jobs_in.models import Job


def test_spelled_out_and_acronym_org_merge() -> None:
    """One site writes the employer out, another uses its initials."""
    rows = [
        Job(
            title="National Seeds Corporation 177 Trainee Online Form 2027",
            organization="National Seeds Corporation",
            vacancies=177,
            last_date=date(2027, 1, 8),
        ),
        Job(
            title="NSC Trainee Recruitment 2026-27 – Apply Online for 177 MT &",
            organization="NSC",
            vacancies=177,
            last_date=date(2027, 1, 8),
        ),
    ]
    kept, merged = merge(rows)
    assert merged == 1 and len(kept) == 1


def test_acronym_of_one_org_is_not_enough_on_its_own() -> None:
    """Initials only count when they match the *other* employer's name."""
    a = Job(title="NSC Trainee Online Form 2027", organization="National Seeds Corporation")
    b = Job(title="NSC Football Coach Vacancy 2026", organization="National Sports Council")
    assert _same_organisation(a, b) is False


def test_acronym_requires_two_letters() -> None:
    """A one-letter initial is noise, not an employer."""
    a = Job(title="X Online Form", organization="Xerox India")
    b = Job(title="X Clerk Recruitment", organization="X")
    assert _same_organisation(a, b) is False


def test_same_first_word_and_one_more_counts() -> None:
    a = Job(title="Bank of Baroda Professional Recruitment", organization="Bank of Baroda")
    b = Job(title="BOB Professional Online Form 2026", organization="Bank of Baroda")
    assert _same_organisation(a, b) is True
