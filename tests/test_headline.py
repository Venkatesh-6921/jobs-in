from jobs_in.parse import headline


def test_dash_cuts_headline_from_snippet() -> None:
    raw = (
        "NSC Trainee Recruitment 2026-27 – Apply Online for 177 MT & Trainee "
        "(Graduate, Diploma, B.Com, MBA, PG Degree) 08 Jan 2027"
    )
    assert headline(raw) == "NSC Trainee Recruitment 2026-27"


def test_hyphen_and_pipe_also_cut() -> None:
    assert headline("SSC GD Constable Recruitment 2026 - Apply Online for 39,481 Posts") == (
        "SSC GD Constable Recruitment 2026"
    )
    assert headline("Bank of Baroda 837 Professionals Online Form 2026 | Apply Now") == (
        "Bank of Baroda 837 Professionals Online Form 2026"
    )


def test_short_prefix_before_separator_is_kept() -> None:
    # A 5-character prefix is a real title, not a snippet.
    assert headline("Bihar: 10th Pass Jobs 2026") == "Bihar: 10th Pass Jobs 2026"


def test_plain_headline_untouched() -> None:
    assert headline("DSSSB Jr Engineer, MTS Apply Online") == "DSSSB Jr Engineer, MTS Apply Online"


def test_overlong_headline_is_capped_on_a_word_boundary() -> None:
    raw = " ".join(["Recruitment"] * 40)
    out = headline(raw)
    assert len(out) <= 121
    assert out.endswith("…")
    assert not out.endswith(" …")


def test_whitespace_and_markup_are_cleaned() -> None:
    assert headline("<b>SSC  CGL</b>  2026") == "SSC CGL 2026"
    assert headline("  Delhi    Police\tConstable  ") == "Delhi Police Constable"
