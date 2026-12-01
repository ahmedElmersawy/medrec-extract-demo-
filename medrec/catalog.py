"""Canonical lab-test catalog (config/tests_catalog.yaml) + Arabic-aware name/unit normalization."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

from medrec import CONFIG_DIR

# ---------------------------------------------------------------- name normalization

_AR_DIACRITICS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭ]")
_AR_LETTER_MAP = str.maketrans(
    {
        "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
        "ى": "ي", "ئ": "ي", "ی": "ي",
        "ؤ": "و",
        "ة": "ه",
        "ك": "ك", "ک": "ك",
    }
)
_PUNCT = re.compile(r"[^\w%#+\s]", re.UNICODE)


def normalize_name(text: str) -> str:
    """Arabic-aware normalization for matching test names (NOT for display or storage)."""
    s = unicodedata.normalize("NFKC", text)  # also folds Arabic presentation forms
    s = s.replace("ـ", "")  # tatweel
    s = _AR_DIACRITICS.sub("", s)
    s = s.translate(_AR_LETTER_MAP).casefold()
    s = _PUNCT.sub(" ", s)
    words = []
    for w in s.split():
        if w.startswith("ال") and len(w) > 3 and re.match(r"[؀-ۿ]", w):
            w = w[2:]  # drop the Arabic definite article
        words.append(w)
    return " ".join(words)


def _name_variants(raw: str) -> list[str]:
    """Full name, name without parentheticals, and each parenthetical on its own."""
    variants = [raw]
    inner = re.findall(r"\(([^)]*)\)", raw)
    outer = re.sub(r"\([^)]*\)", " ", raw)
    if inner:
        variants.append(outer)
        variants.extend(inner)
    return [v for v in (normalize_name(x) for x in variants) if v]


# ---------------------------------------------------------------- unit normalization


def normalize_unit(unit: str) -> str:
    """Canonical spelling for comparing units. Never used to convert values."""
    s = unicodedata.normalize("NFKC", unit)  # µ -> μ, ³ -> 3, ² -> 2
    s = s.replace("μ", "u").replace("×", "x").replace("*", "^")
    s = s.casefold().replace(" ", "")
    s = re.sub(r"10e(\d)", r"10^\1", s)
    s = re.sub(r"10(\d)(?=/)", r"10^\1", s)  # "x103/uL" (lost superscript) -> "x10^3/uL"
    s = re.sub(r"^x(?=10\^)", "", s)  # "x10^3/uL" == "10^3/uL" for comparison
    return s


# ---------------------------------------------------------------- catalog


@dataclass(frozen=True)
class TestDef:
    canonical: str
    display: str
    units: dict[str, tuple[float, float]]  # normalized unit -> plausible (low, high)


class Catalog:
    def __init__(self, tests: dict[str, TestDef], synonyms: dict[str, set[str]]):
        self.tests = tests
        self._synonyms = synonyms

    @classmethod
    def load(cls, path: Path | None = None) -> Catalog:
        data = yaml.safe_load((path or CONFIG_DIR / "tests_catalog.yaml").read_text(encoding="utf-8"))
        tests: dict[str, TestDef] = {}
        synonyms: dict[str, set[str]] = {}
        for key, spec in data["tests"].items():
            units = {normalize_unit(u): (float(r[0]), float(r[1])) for u, r in spec["units"].items()}
            tests[key] = TestDef(key, spec.get("display", key), units)
            for syn in [key, spec.get("display", key), *spec.get("synonyms", [])]:
                synonyms.setdefault(normalize_name(str(syn)), set()).add(key)
        return cls(tests, synonyms)

    def candidates(self, name_raw: str) -> set[str]:
        """All canonical tests whose synonyms match any variant of the printed name."""
        found: set[str] = set()
        for v in _name_variants(name_raw):
            if v in self._synonyms:
                found |= self._synonyms[v]
                if len(self._synonyms[v]) == 1:
                    # an unambiguous full-name match wins over parenthetical fragments
                    return set(self._synonyms[v])
        return found

    def canonical_for(self, name_raw: str, unit_raw: str | None = None) -> str | None:
        """Exact (normalized) synonym match only; the unit may break ties. Otherwise None."""
        cands = self.candidates(name_raw)
        if len(cands) == 1:
            return next(iter(cands))
        if len(cands) > 1 and unit_raw:
            u = normalize_unit(unit_raw)
            by_unit = [c for c in cands if u in self.tests[c].units]
            if len(by_unit) == 1:
                return by_unit[0]
        return None

    def unit_allowed(self, canonical: str, unit_raw: str) -> bool:
        return normalize_unit(unit_raw) in self.tests[canonical].units

    def plausible_range(self, canonical: str, unit_raw: str) -> tuple[float, float] | None:
        return self.tests[canonical].units.get(normalize_unit(unit_raw))


@lru_cache(maxsize=1)
def default_catalog() -> Catalog:
    return Catalog.load()
