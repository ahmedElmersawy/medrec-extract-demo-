"""Positions are computed by code from the printed value and the printed range, never by the model."""

from __future__ import annotations

import pytest

from translator.facts import lab_facts, range_depends_on_group


@pytest.mark.parametrize(("value", "rng", "pos"), [
    ("13.5", "12-16", "within_range"),
    ("17.2", "12-16", "above_range"),
    ("9.1", "12-16", "below_range"),
    ("١٧٫٢", "١٢ - ١٦", "above_range"),          # Arabic-Indic digits
    ("4.2", "< 5.7", "within_range"),
    ("6.0", "< 5.7", "above_range"),
    ("16", "12-16", "within_range"),               # edge is inclusive
])
def test_position(value, rng, pos):
    assert lab_facts("Hemoglobin", value, "g/dL", rng, None).position == pos


@pytest.mark.parametrize("rng", [
    "M: 13-17 F: 12-15",
    "Male 13-17",
    "Adult: 4-10",
    "ذكور ١٣-١٧ إناث ١٢-١٥",
    "13-17 / 12-15",
    "Follicular phase 2-10",
])
def test_group_ranges_are_not_compared(rng):
    assert range_depends_on_group(rng)
    f = lab_facts("Hemoglobin", "14", "g/dL", rng, None)
    assert (f.position, f.not_compared_reason) == ("not_compared", "range_depends_on_group")


@pytest.mark.parametrize("rng", ["12-16", "80 - 100 fL", "3.5-5.1 mmol/L", "< 200 mg/dL", "0.4-4.0 mIU/L"])
def test_plain_ranges_are_not_group_ranges(rng):
    assert not range_depends_on_group(rng)


def test_no_range():
    f = lab_facts("Hemoglobin", "14", "g/dL", None, None)
    assert (f.position, f.not_compared_reason) == ("not_compared", "no_range")


def test_text_result():
    assert lab_facts("HBsAg", "Negative", None, "Negative", None).position == "within_range"
    f = lab_facts("HBsAg", "Positive", None, "Negative", None)
    assert (f.position, f.not_compared_reason) == ("not_compared", "result_not_numeric")
    assert lab_facts("Culture", "see comment", None, None, None).not_compared_reason == "result_not_numeric"


def test_limit_value_against_range_is_not_guessed():
    f = lab_facts("CRP", "<5", "mg/L", "3-10", None)
    assert (f.position, f.not_compared_reason) == ("not_compared", "result_on_range_edge")
    assert lab_facts("CRP", "<0.5", "mg/L", "0-5", None).position == "within_range"


def test_printed_flag_disagreement_needs_review():
    f = lab_facts("Hemoglobin", "13.5", "g/dL", "12-16", "H")
    assert f.printed_flag_disagrees and f.needs_review
    g = lab_facts("Hemoglobin", "17.5", "g/dL", "12-16", "H")
    assert not g.printed_flag_disagrees and not g.needs_review


def test_implausible_value_is_not_compared():
    f = lab_facts("Hemoglobin", "135", "g/dL", "12-16", None)
    assert (f.position, f.not_compared_reason) == ("not_compared", "result_needs_checking")
    assert f.needs_review
