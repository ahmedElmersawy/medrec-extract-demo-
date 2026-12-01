import math

import pytest

from medrec.parsing import (
    compute_flag,
    flags_disagree,
    normalize_digits,
    parse_date,
    parse_ref_range,
    parse_value,
)

# ---------------------------------------------------------------- digit normalization


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("٦٫٨", "6.8"),  # Arabic-Indic digits + Arabic decimal separator
        ("۱۲۳", "123"),  # Eastern Arabic-Indic (Persian) digits
        ("١٣٫٥", "13.5"),
        ("‏٤٫٠‎", "4.0"),  # bidi marks stripped
        ("12 500", "12 500"),  # NBSP -> space
        ("−2", "-2"),  # unicode minus
        ("１２", "12"),  # full-width (NFKC)
    ],
)
def test_normalize_digits(raw, expected):
    assert normalize_digits(raw) == expected


@pytest.mark.parametrize(
    "raw, num, qual",
    [
        ("6.8", 6.8, None),
        ("6,8", 6.8, None),  # comma decimal
        ("٦٫٨", 6.8, None),
        ("<0.5", 0.5, "<"),
        ("< 0.5", 0.5, "<"),
        ("<٠٫٥", 0.5, "<"),
        (">1000", 1000.0, ">"),
        ("≥ 60", 60.0, ">="),
        ("أقل من 5", 5.0, "<"),
        ("13.5", 13.5, None),
        ("-2.0", -2.0, None),
        ("1,234.5", 1234.5, None),
        ("1.234,5", 1234.5, None),
        ("0,125", 0.125, None),
        ("6.8 H", 6.8, None),  # trailing printed flag stripped (rule recorded)
        ("6.8*", 6.8, None),
    ],
)
def test_parse_value(raw, num, qual):
    pv = parse_value(raw)
    assert pv.error is None
    assert pv.numeric == pytest.approx(num)
    assert pv.qualifier == qual


def test_parse_value_records_rules():
    assert "comma_as_decimal_separator" in parse_value("6,8").rules
    assert "stripped_trailing_flag" in parse_value("6.8 H").rules
    assert "digits_or_marks_normalized" in parse_value("٦٫٨").rules
    # 250,000 is read as thousands but flagged ambiguous (could be a decimal comma)
    pv = parse_value("250,000")
    assert pv.numeric == 250000 and "comma_as_thousands_separator_ambiguous" in pv.rules


@pytest.mark.parametrize("raw, err", [("", "empty"), (None, "empty"), ("Negative", "non_numeric"),
                                      ("1.2.3", "malformed_number"), ("1.5 x10^3", "malformed_number")])
def test_parse_value_errors_never_guess(raw, err):
    pv = parse_value(raw)
    assert pv.numeric is None and pv.error == err


# ---------------------------------------------------------------- reference ranges


@pytest.mark.parametrize(
    "raw, low, high",
    [
        ("4.0-5.6", 4.0, 5.6),
        ("4.0 – 5.6", 4.0, 5.6),  # en dash
        ("4.0 — 5.6", 4.0, 5.6),  # em dash
        ("4.0 to 5.6", 4.0, 5.6),
        ("٤٫٠ - ٥٫٦", 4.0, 5.6),  # Arabic digits
        ("4,0 - 5,6", 4.0, 5.6),  # comma decimals
        ("(13.5 - 17.5)", 13.5, 17.5),
        ("70 - 100 mg/dL", 70, 100),  # trailing unit tolerated
        ("< 200", None, 200),
        ("<200", None, 200),
        ("> 40", 40, None),
        ("up to 34", None, 34),
        ("Desirable: < 200", None, 200),
        ("-2 - 2", -2, 2),
        ("من ٤ إلى ١٠", 4, 10),  # "from 4 to 10"
        ("from 4 to 10", 4, 10),
    ],
)
def test_parse_ref_range(raw, low, high):
    pr = parse_ref_range(raw)
    assert pr.error is None, pr
    assert pr.low == (None if low is None else pytest.approx(low))
    assert pr.high == (None if high is None else pytest.approx(high))


def test_arabic_range_read_in_visual_ltr_order_is_swapped_with_rule():
    pr = parse_ref_range("١١٫٠ - ٤٫٠")  # how "٤٫٠ - ١١٫٠" looks when read left-to-right
    assert (pr.low, pr.high, pr.error) == (4.0, 11.0, None)
    assert "rtl_visual_order_swapped" in pr.rules
    assert parse_ref_range("11.0 - 4.0").error == "low_not_below_high"  # ASCII: still an error


def test_ref_range_inclusivity():
    assert parse_ref_range("< 200").high_inclusive is False
    assert parse_ref_range("<= 200").high_inclusive is True
    assert parse_ref_range("up to 34").high_inclusive is True
    assert parse_ref_range("> 40").low_inclusive is False
    assert parse_ref_range("4.0-5.6").low_inclusive is True


@pytest.mark.parametrize(
    "raw, err",
    [
        ("", "empty"),
        (None, "empty"),
        ("Negative", "unparsed"),
        ("5.6 - 4.0", "low_not_below_high"),
        ("Male: 13-17 Female: 12-15", "multiple_ranges"),
        ("13-17; 12-15", "multiple_ranges"),
    ],
)
def test_parse_ref_range_errors(raw, err):
    assert parse_ref_range(raw).error == err


# ---------------------------------------------------------------- flag computation


@pytest.mark.parametrize(
    "value, rng, flag",
    [
        ("5.0", "4.0-5.6", "normal"),
        ("4.0", "4.0-5.6", "normal"),  # inclusive bound
        ("5.6", "4.0-5.6", "normal"),
        ("3.9", "4.0-5.6", "low"),
        ("6.8", "4.0-5.6", "high"),
        ("199", "< 200", "normal"),
        ("200", "< 200", "high"),  # exclusive upper bound
        ("40", "> 40", "low"),  # exclusive lower bound
        ("41", "> 40", "normal"),
        ("<0.5", "0 - 5", "normal"),  # whole interval [0, 0.5) inside range
        ("<0.5", "1 - 5", "low"),  # whole interval below 1
        ("<0.5", "0.3 - 5", "unknown"),  # straddles the lower bound
        (">1000", "< 200", "high"),
        (">150", "> 40", "normal"),
        (">30", "40 - 60", "unknown"),
        ("٦٫٨", "٤٫٠ - ٥٫٦", "high"),
        ("Negative", "4.0-5.6", "unknown"),
        ("5.0", None, "unknown"),
        ("5.0", "5.6 - 4.0", "unknown"),  # invalid range never yields normal
    ],
)
def test_compute_flag(value, rng, flag):
    assert compute_flag(parse_value(value), parse_ref_range(rng)) == flag


@pytest.mark.parametrize(
    "printed, computed, disagree",
    [
        ("H", "high", False),
        ("H", "normal", True),
        ("L", "high", True),
        ("*", "normal", True),  # printed "abnormal" vs computed normal
        ("*", "high", False),
        (None, "high", False),  # absence of a printed flag is not a disagreement
        ("H", "unknown", False),
        ("مرتفع", "high", False),
        ("XYZ", "normal", False),  # unrecognised printed flags never auto-disagree
    ],
)
def test_flags_disagree(printed, computed, disagree):
    assert flags_disagree(printed, computed) is disagree


# ---------------------------------------------------------------- dates


@pytest.mark.parametrize(
    "raw, iso",
    [
        ("2026-03-14", "2026-03-14"),
        ("14/03/2026", "2026-03-14"),
        ("14-03-2026 08:30", "2026-03-14"),
        ("03/04/2026", "2026-04-03"),  # ambiguous -> day-first (Saudi convention)
        ("12/25/2026", "2026-12-25"),  # second field > 12 -> month-first
        ("14 Mar 2026", "2026-03-14"),
        ("March 14, 2026", "2026-03-14"),
        ("١٤/٠٣/٢٠٢٦", "2026-03-14"),
        ("14 مارس 2026", "2026-03-14"),
    ],
)
def test_parse_date(raw, iso):
    assert parse_date(raw).iso == iso


def test_parse_date_rules_and_errors():
    assert "dmy_assumed_ambiguous" in parse_date("03/04/2026").rules
    assert parse_date("31/02/2026").error == "invalid_date"
    assert parse_date("yesterday").error == "unparsed"
    assert parse_date(None).error == "empty"


def test_parse_hijri_date():
    pd = parse_date("1447/06/10")
    assert pd.error is None and "hijri_umm_al_qura_to_gregorian" in pd.rules
    assert pd.iso is not None and pd.iso.startswith("2025-")
