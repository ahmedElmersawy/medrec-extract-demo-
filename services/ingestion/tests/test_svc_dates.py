"""report_date is ISO only when Gregorian and unambiguous (D41)."""

from __future__ import annotations

import pytest

from app.services.dates import iso_report_date


@pytest.mark.parametrize("raw,day_first,expected", [
    ("2026-03-04", False, ("2026-03-04", None)),
    ("٢٠٢٦/٠٣/٠٤", False, ("2026-03-04", None)),
    ("25/03/2026", False, ("2026-03-25", None)),          # day > 12: unambiguous
    ("03/25/2026", False, ("2026-03-25", None)),          # month-first, unambiguous
    ("4 March 2026", False, ("2026-03-04", None)),
    ("04/03/2026", False, (None, "report_date_ambiguous_day_month")),
    ("04/03/2026", True, ("2026-03-04", None)),
    ("١٥/٠٩/١٤٤٧هـ", False, (None, "report_date_hijri_not_converted")),
    ("1447/09/15", True, (None, "report_date_hijri_not_converted")),
    ("sometime last spring", False, (None, "report_date_unparsed")),
    (None, False, (None, None)),
    ("  ", False, (None, None)),
])
def test_iso_report_date(raw, day_first, expected):
    assert iso_report_date(raw, day_first=day_first) == expected


def test_gregorian_printed_next_to_hijri_wins():
    assert iso_report_date("2026-03-04 م (١٤٤٧/٠٩/١٥ هـ)", day_first=False) == ("2026-03-04", None)
    assert iso_report_date("٢٠٢٦-٠٣-٠٤ م (١٤٤٧/٠٩/١٥ هـ)", day_first=False) == ("2026-03-04", None)
