"""Deterministic facts about each lab result. Computed by code only; the LLM never decides them.

For every result: is the printed value below, within or above the range printed on the same report,
or can it not be compared (and why). Values and ranges are never changed or converted.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from medrec.catalog import default_catalog
from medrec.parsing import (
    compute_flag,
    flags_disagree,
    interpret_printed_flag,
    normalize_digits,
    parse_ref_range,
    parse_value,
)

Position = Literal["below_range", "within_range", "above_range", "not_compared"]
NotComparedReason = Literal[
    "no_range",                 # no reference range printed
    "range_depends_on_group",   # range is for a sex or age group (or several ranges printed)
    "range_not_understood",     # range printed in a form the code cannot read safely
    "result_not_numeric",       # e.g. "Positive", "see comment"
    "result_not_understood",    # digits present but the number cannot be read safely
    "result_needs_checking",    # value is outside what is physically plausible for the test/unit
    "result_on_range_edge",     # e.g. "<5" against a range 3-10: cannot tell
]

# Sex / age / group labels. A range printed for one group cannot be compared: we do not know which
# group the patient belongs to, and parse_ref_range("M: 13-17 F: 12-15") would silently take the first.
_GROUP = re.compile(
    r"(?<![a-z])(m|f|male|females?|males?|men|women|boys?|girls?|adults?|child|children|infants?|newborns?|"
    r"neonates?|pregnan\w*|age|aged|years?|yrs?|y/o|premenopausal|postmenopausal|follicular|luteal|"
    r"ovulat\w*|trimester)(?![a-z])"
    r"|ذكور|ذكر|إناث|اناث|أنثى|انثى|رجال|نساء|أطفال|اطفال|طفل|بالغين|بالغ|حوامل|حامل|سنة|سنوات|عمر",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_QUALITATIVE = {
    "negative", "positive", "nil", "absent", "present", "not detected", "detected", "non reactive",
    "non-reactive", "reactive", "normal", "trace", "سلبي", "إيجابي", "ايجابي", "طبيعي",
}


@dataclass(frozen=True)
class LabFacts:
    position: Position
    not_compared_reason: NotComparedReason | None
    printed_flag_meaning: str | None      # high/low/abnormal/normal/unrecognised, from the printed flag
    printed_flag_disagrees: bool          # printed flag contradicts the computed position
    canonical_test: str | None            # catalog key when the printed name matches exactly, else None
    needs_review: bool                    # a person should look at this result before relying on it


def range_depends_on_group(rng: str) -> bool:
    s = normalize_digits(rng)
    if _GROUP.search(s):
        return True
    # two or more separate "a-b" pairs means several ranges even without a label
    return len(re.findall(r"\d+(?:[.,]\d+)?\s*(?:-|–|—|to)\s*\d", s)) > 1


def _qualitative(s: str | None) -> str | None:
    if not s:
        return None
    t = re.sub(r"\s+", " ", s.strip().strip("()[]").casefold())
    return t if t in _QUALITATIVE else None


def lab_facts(test_name: str | None, value: str | None, unit: str | None,
              reference_range: str | None, flag: str | None) -> LabFacts:
    printed = interpret_printed_flag(flag)
    canonical = default_catalog().canonical_for(test_name, unit) if test_name else None

    def out(pos: Position, reason: NotComparedReason | None = None, disagree: bool = False,
            review: bool = False) -> LabFacts:
        return LabFacts(pos, reason, printed, disagree, canonical, review or disagree)

    # Qualitative results ("Negative" with range "Negative"): only an exact word match counts as within.
    qv, qr = _qualitative(value), _qualitative(reference_range)
    if qv and qr:
        return out("within_range") if qv == qr else out("not_compared", "result_not_numeric")

    v = parse_value(value)
    if v.error == "empty" or v.error == "non_numeric":
        return out("not_compared", "result_not_numeric")
    if v.error:
        return out("not_compared", "result_not_understood", review=True)

    # Plausibility: a value far outside what the test can physically be is more likely a reading error.
    if canonical and unit and v.numeric is not None and v.qualifier is None:
        plaus = default_catalog().plausible_range(canonical, unit)
        if plaus and not (plaus[0] <= v.numeric <= plaus[1]):
            return out("not_compared", "result_needs_checking", review=True)

    if not reference_range or not normalize_digits(reference_range).strip():
        return out("not_compared", "no_range")
    if range_depends_on_group(reference_range):
        return out("not_compared", "range_depends_on_group")
    r = parse_ref_range(reference_range)
    if r.error == "multiple_ranges":
        return out("not_compared", "range_depends_on_group")
    if r.error:
        return out("not_compared", "range_not_understood")

    computed = compute_flag(v, r)
    disagree = flags_disagree(flag, computed)
    if computed == "unknown":
        return out("not_compared", "result_on_range_edge")
    pos: Position = {"low": "below_range", "normal": "within_range", "high": "above_range"}[computed]
    return out(pos, None, disagree)


def digits_in(*texts: str | None) -> set[str]:
    """Every number written in the given texts (Arabic-Indic digits normalised)."""
    found: set[str] = set()
    for t in texts:
        if t:
            found |= {n.replace(",", ".") for n in _NUMBER.findall(normalize_digits(t))}
    return found
