"""Normalised, fuzzy matching of a model's quote against the transcript (S5). Arabic-aware: diacritics, tatweel,
alef / ya / ta-marbuta forms and digits are normalised; punctuation is ignored."""

from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz

from medrec.parsing import normalize_digits

_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_AR = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_NONWORD = re.compile(r"[^\w]+")
QUOTE_MIN = 90  # rapidfuzz partial_ratio for "the quote is in the transcript"


def norm(s: str) -> str:
    s = normalize_digits(unicodedata.normalize("NFKC", s or ""))
    s = _DIACRITICS.sub("", s).translate(_AR).casefold()
    return _NONWORD.sub(" ", s).strip()


def find(quote: str, texts: list[str]) -> int | None:
    """Index of the transcript segment that contains the quote (exact after normalising, else best fuzzy match
    >= QUOTE_MIN, also across two neighbouring segments). None = not found."""
    q = norm(quote)
    if len(q) < 3:
        return None
    normed = [norm(t) for t in texts]
    for i, t in enumerate(normed):
        if q in t:
            return i
    best, best_i = 0.0, None
    for i, t in enumerate(normed):
        window = t + " " + normed[i + 1] if i + 1 < len(normed) else t
        score = fuzz.partial_ratio(q, window) if len(q) <= len(window) else fuzz.ratio(q, window)
        if score > best:
            best, best_i = score, i
    return best_i if best >= QUOTE_MIN else None


def numbers(s: str | None) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", normalize_digits(s or "")))


def mostly_arabic(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    ar = sum(1 for c in letters if "؀" <= c <= "ۿ" or "ݐ" <= c <= "ݿ")
    return ar / len(letters) >= 0.4
