"""Junk filtering.

The list is tested against real headlines seen in live runs: exam notices and
site chrome must be rejected, and real vacancies must survive. Getting this
wrong in either direction is the difference between a feed and a dump.
"""

import pytest

from jobs_in.sources.base import is_junk

JUNK = [
    "UPPSC Pre 2026 Admit Card",
    "CTET 2026 Exam City Details",
    "Allahabad HC RO / ARO Admit Card 2026",
    "BSF Water Wing Various Post 2024 Result 2026",
    "UPSSSC Auditor Pay Mains Exam Fees 2026",
    "Railway RRB Station Master Correction / Edit Form 2026",
    "NIELIT CCC Online Form 2026",
    "UP Scholarship Online Form 2026 (All Course)",
    "BIET Jhansi Revised Final Schedule 2026 Out",
    "IGNOU January 2027 Re-Registration Started",
    "UP DELED 2023 Certificate Download",
    "Nagaon University End-Term Exam Routine 2026 Out",
    "Login",
    "Privacy Policy",
    "Skip to content",
]

REAL = [
    "UPSSSC Lower PCS Inter Level Online Form 2026",
    "BPSC AEDO Online Form 2026",
    "RBI Grade A Officer Online Form 2026",
    "HPRCA Teacher Online Form 2026 (2423 Vacancy)",
    "NSC Trainee Recruitment 2026-27 – Apply Online for 177 MT",
    "UP Police Sub Inspector SI Bharti 2026 – Apply Online for 1668",
    "KEA FDA SDA Online Form 2026 (5,431 Vacancy)",
]


@pytest.mark.parametrize("title", JUNK)
def test_junk_is_rejected(title: str) -> None:
    assert is_junk(title), title


@pytest.mark.parametrize("title", REAL)
def test_real_vacancy_survives(title: str) -> None:
    assert not is_junk(title), title


def test_short_titles_are_chrome() -> None:
    assert is_junk("Home")
    assert is_junk("Register")


def test_empty_is_junk() -> None:
    assert is_junk("")
    assert is_junk("   ")
