"""Normalised, fuzzy matching of a model's quote against the transcript (S5). Arabic-aware: diacritics, tatweel,
alef / ya / ta-marbuta forms and digits are normalised; punctuation is ignored."""

from __future__ import annotations

import re
import unicodedata

from rapidfuzz import fuzz
from rapidfuzz.distance import Levenshtein

from medrec.parsing import normalize_digits

_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_AR = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})
_NONWORD = re.compile(r"[^\w]+")
QUOTE_MIN = 90  # rapidfuzz partial_ratio for "the quote is in the transcript"


# Hesitation sounds that transcribers keep and models drop from quotes (or the other way round).
FILLERS = frozenset({"um", "umm", "uh", "uhm", "er", "erm", "ah", "hmm", "mm", "mhm", "اه", "ام", "امم", "ممم"})
_ELLIPSIS = re.compile(r"\.\.\.+|…")
WINDOW = 3  # a quote may run over up to this many neighbouring transcript segments
PART_GAP = 3  # parts of a quote cut with "..." must be within this many segments of each other


# Units written in several ways ("300 milligrams" in the quote, "300 mg" in the transcript).
UNITS = {"milligram": "mg", "milligrams": "mg", "milligramme": "mg", "milligrammes": "mg", "ملغ": "mg", "ملجم": "mg",
         "مليجرام": "mg", "مليغرام": "mg", "microgram": "mcg", "micrograms": "mcg", "ميكروغرام": "mcg",
         "ميكروجرام": "mcg", "millilitre": "ml", "milliliter": "ml", "millilitres": "ml", "milliliters": "ml",
         "مل": "ml"}
_UNIT_WORDS = frozenset(UNITS.values()) | {"iu", "g", "units"}  # always checked word by word: a wrong unit is a wrong dose
_AL = ("وال", "بال", "فال", "كال", "ال")  # Arabic "the" (with "and" / "with"...) in front of a word


# Small numbers said as words on one side and written as digits on the other (after _AR: ة -> ه).
NUMBER_WORDS = {w: str(n) for n, ws in enumerate([
    (), ("واحد", "واحده", "one"), ("اثنين", "ثنتين", "two"), ("ثلاث", "ثلاثه", "three"), ("اربع", "اربعه", "four"),
    ("خمس", "خمسه", "five"), ("سته", "six"), ("سبع", "سبعه", "seven"), ("ثمان", "ثمانيه", "eight"),
    ("تسع", "تسعه", "nine"), ("عشر", "عشره", "ten")]) for w in ws}


def _word(w: str) -> str:
    if w.startswith("و") and w[1:] in NUMBER_WORDS:  # "وعشر" = "and ten"
        w = w[1:]
    w = NUMBER_WORDS.get(w) or UNITS.get(w, w)
    for p in _AL:
        if w.startswith(p) and len(w) - len(p) >= 3:
            return w[len(p):]
    return w


def norm(s: str) -> str:
    s = normalize_digits(unicodedata.normalize("NFKC", s or ""))
    s = _DIACRITICS.sub("", s).translate(_AR).casefold()
    return " ".join(_word(w) for w in _NONWORD.sub(" ", s).split() if w not in FILLERS)


def _close(w: str, x: str) -> bool:
    """Same word up to a small spelling slip: at most one changed letter per 5 letters (at least one)."""
    return abs(len(w) - len(x)) <= 2 and Levenshtein.distance(w, x) <= max(1, len(w) // 5)


def _words_there(q: str, window: str, protect: frozenset[str]) -> bool:
    """A swapped name ("Ibuprofen" for "Nurofen") changes few characters of a long quote, so a fuzzy match also
    needs its words of 4+ letters in the window (small spelling slips and words run together are fine), and its
    numbers and units exactly. A long quote (6+ such words) may have ONE word that is not there (a paraphrased verb),
    unless that word is part of the item's own name."""
    words = window.split()
    glued = window.replace(" ", "")
    long = [w for w in q.split() if len(w) >= 4 or w.isdigit() or w in _UNIT_WORDS]
    exact = [w for w in long if w.isdigit() or w in _UNIT_WORDS]  # a wrong number or unit is a wrong dose
    if any(w not in words for w in exact):
        return False
    missing = [w for w in long if w not in exact and not (any(_close(w, x) for x in words) or w in glued)]
    if not missing:
        return True
    return len(long) >= 6 and len(missing) == 1 and not any(_close(missing[0], p) for p in protect)


def _find_one(q: str, normed: list[str], protect: frozenset[str]) -> int | None:
    for i, t in enumerate(normed):
        if q in t:
            return i
    scored = []
    for i in range(len(normed)):
        window = " ".join(normed[i:i + WINDOW])
        if q in window:
            return i
        score = fuzz.partial_ratio(q, window) if len(q) <= len(window) else fuzz.ratio(q, window)
        scored.append((score, i, window))
    for score, i, window in sorted(scored, key=lambda x: -x[0]):
        if score < QUOTE_MIN:
            break
        if _words_there(q, window, protect):
            return i
    return None


def find(quote: str, texts: list[str], name: str | None = None) -> int | None:
    """Index of the transcript segment where the quote is (exact after normalising, else best fuzzy match
    >= QUOTE_MIN; a quote may run over up to WINDOW neighbouring segments). A quote the model shortened with "..."
    counts only if EVERY part is found, close together. Filler sounds (um, uh) are ignored. `name` = the item's name:
    its words must never be the one word a long quote is allowed to miss. None = not found."""
    protect = frozenset(w for w in norm(name or "").split() if len(w) >= 4)
    parts = [norm(p) for p in _ELLIPSIS.split(quote or "")]
    parts = [p for p in parts if p]
    if not parts or sum(len(p) for p in parts) < 3:
        return None
    normed = [norm(t) for t in texts]
    whole = _find_one(" ".join(parts), normed, protect)
    if whole is not None or len(parts) == 1:
        return whole
    if any(len(p.split()) < 2 for p in parts):  # a one-word scrap proves nothing
        return None
    found = [_find_one(p, normed, protect) for p in parts]
    if any(i is None for i in found):
        return None
    return found[0] if max(found) - min(found) <= PART_GAP else None  # type: ignore[type-var,operator]


def numbers(s: str | None) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", normalize_digits(s or "")))


def mostly_arabic(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    ar = sum(1 for c in letters if "؀" <= c <= "ۿ" or "ݐ" <= c <= "ݿ")
    return ar / len(letters) >= 0.4
