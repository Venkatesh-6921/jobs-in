from jobs_in.states import detect


def test_board_acronyms_map_to_states() -> None:
    assert detect("UPSSSC Lower PCS Inter Level Online Form 2026") == ("Uttar Pradesh", "UP")
    assert detect("TNRD Krishnagiri Village Panchayat Secretary") == ("Tamil Nadu", "TN")
    assert detect("Gujarat Police 13,152 Various Posts") == ("Gujarat", "GJ")


def test_cities_map_to_states() -> None:
    assert detect("Mumbai Port Trust Driver") == ("Maharashtra", "MH")
    assert detect("Bengaluru Metro Junior Engineer") == ("Karnataka", "KA")


def test_national_post_stays_all_india() -> None:
    assert detect("RBI Grade A Officer Online Form 2026") == ("All India", "")
    assert detect("UPSC CDS I Online Form 2027") == ("All India", "")


def test_up_prefix_only_as_a_word() -> None:
    assert detect("UP Ayodhya ECCE Educator Online Form 2026") == ("Uttar Pradesh", "UP")
    # "upper" must not match, and "UPSC" must not match as "up".
    assert detect("Upper Division Clerk Recruitment") == ("All India", "")
    assert detect("UPSC CDS I Online Form 2027") == ("All India", "")


def test_goa_does_not_match_inside_a_word() -> None:
    assert detect("Goalkeeper Coach Required") == ("All India", "")


def test_empty_is_all_india() -> None:
    assert detect("") == ("All India", "")
