"""report_date: ISO only when Gregorian and unambiguous (correction 6, D41). Reuses part-1
`medrec.parsing.parse_date`; Hijri is NOT converted here (deferred), the original is kept."""

from __future__ import annotations

from medrec.parsing import parse_date


def iso_report_date(original: str | None, *, day_first: bool) -> tuple[str | None, str | None]:
    """Return (iso_or_None, warning_or_None)."""
    if not original or not original.strip():
        return None, None
    p = parse_date(original)
    hijri = any(r.startswith("hijri") for r in p.rules) or p.error == "hijri_conversion_failed"
    if hijri or (p.iso is None and "هـ" in original):
        return None, "report_date_hijri_not_converted"
    if p.iso is None:
        return None, "report_date_unparsed"
    if "dmy_assumed_ambiguous" in p.rules and not day_first:
        return None, "report_date_ambiguous_day_month"
    return p.iso, None
