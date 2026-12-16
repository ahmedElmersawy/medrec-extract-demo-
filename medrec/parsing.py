"""Deterministic parsing of printed strings: digits, numeric values, reference ranges, dates.

Nothing here is ever delegated to an LLM. Every parse returns the rules it applied so
the raw -> normalized step is auditable, and an `error` instead of a guess when unsure.
"""

from __future__ import annotations

import math
import re
import unicodedata
from dataclasses import dataclass
from datetime import date
from typing import Literal

Flag = Literal["low", "normal", "high", "unknown"]

# ---------------------------------------------------------------- digit normalization

_DIGIT_MAP: dict[int, str] = {}
for _i in range(10):
    _DIGIT_MAP[0x0660 + _i] = str(_i)  # Arabic-Indic ٠-٩
    _DIGIT_MAP[0x06F0 + _i] = str(_i)  # Eastern Arabic-Indic (Persian/Urdu) ۰-۹
_DIGIT_MAP.update(
    {
        0x066B: ".",  # ٫ ARABIC DECIMAL SEPARATOR
        0x066C: ",",  # ٬ ARABIC THOUSANDS SEPARATOR
        0x060C: ",",  # ، ARABIC COMMA (sometimes used as a decimal comma)
        0x2212: "-",  # − MINUS SIGN
        0x00A0: " ",  # NBSP
        0x202F: " ",  # narrow NBSP
        0x2009: " ",  # thin space
    }
)
# Bidi controls and zero-width characters that PDF/OCR text often carries.
_INVISIBLES = re.compile("[\u200b-\u200f\u061c\u202a-\u202e\u2066-\u2069\ufeff]")


def normalize_digits(text: str) -> str:
    """NFKC, strip bidi/zero-width marks, Arabic-Indic digits -> ASCII, ٫ -> '.'."""
    s = unicodedata.normalize("NFKC", text)
    s = _INVISIBLES.sub("", s)
    return s.translate(_DIGIT_MAP)


# ---------------------------------------------------------------- numbers

_NUM_TOKEN = r"[-+]?(?:\d[\d.,]*|[.,]\d+)"
_NUM_FULL = re.compile(rf"^{_NUM_TOKEN}$")


def _to_float(tok: str) -> tuple[float | None, list[str], str | None]:
    """Parse one numeric token. Returns (value, rules, error)."""
    rules: list[str] = []
    t = tok.strip()
    sign = ""
    if t[:1] in "+-":
        sign, t = t[0], t[1:]
    has_c, has_d = "," in t, "." in t
    if has_c and has_d:
        if t.rfind(".") > t.rfind(","):  # 1,234.5
            t = t.replace(",", "")
            rules.append("comma_as_thousands_separator")
        else:  # 1.234,5
            t = t.replace(".", "").replace(",", ".")
            rules.append("european_decimal_comma")
    elif has_c:
        parts = t.split(",")
        if len(parts) > 2:
            if all(len(p) == 3 for p in parts[1:]) and 1 <= len(parts[0]) <= 3:
                t = "".join(parts)
                rules.append("comma_as_thousands_separator")
            else:
                return None, rules, "malformed_number"
        else:
            before, after = parts
            if len(after) == 3 and before not in ("", "0"):
                t = before + after
                rules.append("comma_as_thousands_separator_ambiguous")
            else:
                t = f"{before or '0'}.{after}"
                rules.append("comma_as_decimal_separator")
    elif t.count(".") > 1:
        return None, rules, "malformed_number"
    try:
        v = float(sign + t)
    except ValueError:
        return None, rules, "malformed_number"
    if not math.isfinite(v):
        return None, rules, "malformed_number"
    return v, rules, None


@dataclass(frozen=True)
class ParsedValue:
    numeric: float | None
    qualifier: str | None  # "<", "<=", ">", ">=" or None
    rules: tuple[str, ...]
    error: str | None  # None | "empty" | "non_numeric" | "malformed_number"


_QUALIFIERS = [
    (re.compile(r"^(<=|≤|=<)\s*"), "<="),
    (re.compile(r"^(>=|≥|=>)\s*"), ">="),
    (re.compile(r"^<\s*"), "<"),
    (re.compile(r"^>\s*"), ">"),
    (re.compile(r"^(less than|below|أقل من|اقل من)\s*", re.IGNORECASE), "<"),
    (re.compile(r"^(more than|greater than|above|أكثر من|اكثر من)\s*", re.IGNORECASE), ">"),
]
_TRAILING_FLAG = re.compile(r"(\s*[*!↑↓]+|\s+(?:HH|LL|H|L|HIGH|LOW))$", re.IGNORECASE)


def parse_value(raw: str | None) -> ParsedValue:
    if raw is None or not normalize_digits(raw).strip():
        return ParsedValue(None, None, (), "empty")
    s = normalize_digits(raw).strip()
    rules: list[str] = []
    if s != raw.strip():
        rules.append("digits_or_marks_normalized")
    qualifier = None
    for pat, q in _QUALIFIERS:
        m = pat.match(s)
        if m:
            qualifier, s = q, s[m.end():]
            break
    stripped = _TRAILING_FLAG.sub("", s)
    if stripped != s and _NUM_FULL.match(stripped.strip()):
        rules.append("stripped_trailing_flag")
        s = stripped
    s = s.strip()
    if not _NUM_FULL.match(s):
        err = "non_numeric" if not re.search(r"\d", s) else "malformed_number"
        return ParsedValue(None, qualifier, tuple(rules), err)
    v, r2, err = _to_float(s)
    return ParsedValue(v, qualifier, tuple(rules + r2), err)


# ---------------------------------------------------------------- reference ranges


@dataclass(frozen=True)
class ParsedRange:
    low: float | None
    high: float | None
    low_inclusive: bool
    high_inclusive: bool
    rules: tuple[str, ...]
    error: str | None  # None | "empty" | "unparsed" | "multiple_ranges" | "low_not_below_high"


_SEP = r"(?:-|–|—|~|to|إلى|الى|حتى)"
_RANGE_BETWEEN = re.compile(rf"^({_NUM_TOKEN})\s*{_SEP}\s*({_NUM_TOKEN})(?:\s*[^\d\s].*)?$", re.IGNORECASE)
_RANGE_UPPER = re.compile(
    rf"^(<=|≤|=<|<|up\s*to|upto|less than|below|أقل من|اقل من|حتى)\s*({_NUM_TOKEN})(?:\s*[^\d\s].*)?$", re.IGNORECASE
)
_RANGE_LOWER = re.compile(
    rf"^(>=|≥|=>|>|more than|greater than|above|أكثر من|اكثر من)\s*({_NUM_TOKEN})(?:\s*[^\d\s].*)?$", re.IGNORECASE
)
_LABEL = re.compile(r"^[^\d<>≤≥=+\-.]*?[:：]\s*")


def _has_arabic_digits(s: str) -> bool:
    return any("٠" <= ch <= "٩" or "۰" <= ch <= "۹" for ch in s)


def parse_ref_range(raw: str | None) -> ParsedRange:
    def fail(err: str, rules: list[str] | None = None) -> ParsedRange:
        return ParsedRange(None, None, True, True, tuple(rules or []), err)

    if raw is None or not normalize_digits(raw).strip():
        return fail("empty")
    s = normalize_digits(raw).strip().strip("()[]{} ")
    rules: list[str] = []
    if re.search(r"[;\n|]", s) or len(re.findall(r"\b(male|female|men|women)\b|ذكور|إناث|اناث", s, re.IGNORECASE)) > 1:
        return fail("multiple_ranges")
    m = _LABEL.match(s)
    if m:
        s = s[m.end():]
        rules.append("stripped_label")
    s = re.sub(r"^(?:from|من)\s+", "", s, flags=re.IGNORECASE)

    if m := _RANGE_BETWEEN.match(s):
        lo, r1, e1 = _to_float(m.group(1))
        hi, r2, e2 = _to_float(m.group(2))
        if e1 or e2 or lo is None or hi is None:
            return fail("unparsed", rules)
        rules += r1 + r2
        if lo > hi and _has_arabic_digits(raw):
            # Arabic-Indic ranges are read right-to-left; a left-to-right visual read
            # (vision/OCR) yields "high - low". The interval is the same set; record it.
            lo, hi = hi, lo
            rules.append("rtl_visual_order_swapped")
        if not lo < hi:
            return ParsedRange(lo, hi, True, True, tuple(rules), "low_not_below_high")
        return ParsedRange(lo, hi, True, True, tuple(rules), None)
    if m := _RANGE_UPPER.match(s):
        hi, r, e = _to_float(m.group(2))
        if e or hi is None:
            return fail("unparsed", rules)
        incl = m.group(1).lower().replace(" ", "") in ("<=", "≤", "=<", "upto")
        return ParsedRange(None, hi, True, incl, tuple(rules + r), None)
    if m := _RANGE_LOWER.match(s):
        lo, r, e = _to_float(m.group(2))
        if e or lo is None:
            return fail("unparsed", rules)
        incl = m.group(1) in (">=", "≥", "=>")
        return ParsedRange(lo, None, incl, True, tuple(rules + r), None)
    return fail("unparsed", rules)


# ---------------------------------------------------------------- flag computation


def compute_flag(value: ParsedValue, rng: ParsedRange) -> Flag:
    """Deterministic low/normal/high from the printed range. Never from the LLM.

    The value is treated as an interval: exact -> [v, v]; "<v" -> [0, v) (lab
    quantities are non-negative); ">v" -> (v, inf). The flag is only decided when the
    whole interval falls on one side; otherwise "unknown".
    """
    if value.numeric is None or value.error or rng.error or (rng.low is None and rng.high is None):
        return "unknown"
    v, q = value.numeric, value.qualifier
    a, a_open, b, b_open = v, False, v, False
    if q in ("<", "<="):
        a, a_open = (0.0, False) if v > 0 else (-math.inf, True)
        b, b_open = v, q == "<"
    elif q in (">", ">="):
        a, a_open = v, q == ">"
        b, b_open = math.inf, True

    L, Li, H, Hi = rng.low, rng.low_inclusive, rng.high, rng.high_inclusive
    if L is not None and (b < L or (b == L and (b_open or not Li))):
        return "low"
    if H is not None and (a > H or (a == H and (a_open or not Hi))):
        return "high"
    above_low = L is None or a > L or (a == L and (Li or a_open))
    below_high = H is None or b < H or (b == H and (Hi or b_open))
    return "normal" if above_low and below_high else "unknown"


_PRINTED_FLAG_MAP = {
    "h": "high", "hh": "high", "high": "high", "↑": "high", "مرتفع": "high", "عالي": "high",
    "l": "low", "ll": "low", "low": "low", "↓": "low", "منخفض": "low",
    "*": "abnormal", "!": "abnormal", "a": "abnormal", "abn": "abnormal", "abnormal": "abnormal", "غير طبيعي": "abnormal",
    "n": "normal", "normal": "normal", "طبيعي": "normal",
}


def interpret_printed_flag(raw: str | None) -> str | None:
    """Map a printed flag to high/low/abnormal/normal, or None if absent/unrecognised."""
    if raw is None:
        return None
    s = normalize_digits(raw).strip().casefold()
    if not s:
        return None
    return _PRINTED_FLAG_MAP.get(s, "unrecognised")


def flags_disagree(printed: str | None, computed: Flag) -> bool:
    p = interpret_printed_flag(printed)
    if p is None or p == "unrecognised" or computed == "unknown":
        return False
    if p == "abnormal":
        return computed == "normal"
    return p != computed


# ---------------------------------------------------------------- dates

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4,
    "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9,
    "september": 9, "oct": 10, "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
    "يناير": 1, "فبراير": 2, "مارس": 3, "أبريل": 4, "ابريل": 4, "مايو": 5, "يونيو": 6, "يوليو": 7,
    "أغسطس": 8, "اغسطس": 8, "سبتمبر": 9, "أكتوبر": 10, "اكتوبر": 10, "نوفمبر": 11, "ديسمبر": 12,
}
_MONTH_ALT = "|".join(sorted((re.escape(k) for k in _MONTHS), key=len, reverse=True))


@dataclass(frozen=True)
class ParsedDate:
    iso: str | None
    rules: tuple[str, ...]
    error: str | None  # None | "empty" | "unparsed" | "invalid_date" | "hijri_conversion_failed"


def _hijri_to_gregorian(y: int, m: int, d: int) -> date | None:
    try:
        from hijridate import Hijri

        return Hijri(y, m, d).to_gregorian()
    except Exception:  # noqa: BLE001  any impossible Hijri date: no Gregorian date (fail closed)
        return None


def _build(y: int, m: int, d: int, rules: list[str]) -> ParsedDate:
    if 1300 <= y <= 1500:
        g = _hijri_to_gregorian(y, m, d)
        if g is None:
            return ParsedDate(None, tuple(rules), "hijri_conversion_failed")
        return ParsedDate(g.isoformat(), tuple(rules + ["hijri_umm_al_qura_to_gregorian"]), None)
    try:
        return ParsedDate(date(y, m, d).isoformat(), tuple(rules), None)
    except ValueError:
        return ParsedDate(None, tuple(rules), "invalid_date")


def parse_date(raw: str | None, *, month_first: bool = False) -> ParsedDate:
    """Parse a printed date to ISO 8601. Day-first is assumed for ambiguous numeric dates
    (Saudi convention), or month-first with `month_first` (US convention); the rule is recorded.
    Hijri years (1300-1500) are converted with the Umm al-Qura calendar."""
    if raw is None or not normalize_digits(raw).strip():
        return ParsedDate(None, (), "empty")
    s = normalize_digits(raw).strip()
    if m := re.search(r"(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})", s):
        return _build(int(m[1]), int(m[2]), int(m[3]), ["ymd"])
    if m := re.search(r"(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})", s):
        a, b, y = int(m[1]), int(m[2]), int(m[3])
        if b > 12 and a <= 12:
            return _build(y, a, b, ["mdy_inferred_day_gt_12"])
        if a <= 12 and month_first:
            return _build(y, a, b, ["mdy_assumed_ambiguous"])
        rule = "dmy" if a > 12 else "dmy_assumed_ambiguous"
        return _build(y, b, a, [rule])
    if m := re.search(rf"(\d{{1,2}})[\s\-/.]*({_MONTH_ALT})[\s\-/.,]*(\d{{4}})", s, re.IGNORECASE):
        return _build(int(m[3]), _MONTHS[m[2].lower()], int(m[1]), ["d_monthname_y"])
    if m := re.search(rf"({_MONTH_ALT})[\s\-/.]*(\d{{1,2}}),?[\s\-/.]*(\d{{4}})", s, re.IGNORECASE):
        return _build(int(m[3]), _MONTHS[m[1].lower()], int(m[2]), ["monthname_d_y"])
    return ParsedDate(None, (), "unparsed")
