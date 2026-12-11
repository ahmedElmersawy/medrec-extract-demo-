"""Masks phone numbers, Saudi national ID / Iqama numbers, e-mails and long digit runs in transcript text (S7).
Doses ('500 mg'), dates and short numbers are kept. Works on Arabic-Indic digits too."""

from __future__ import annotations

import re

from medrec.parsing import normalize_digits

MASK = "[•••]"
_D = r"[0-9٠-٩۰-۹]"
_SEP = r"[\s\-.]?"
PATTERNS = [
    re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    # 9+ digits, allowing single spaces / dashes between them (phones, IDs, card numbers)
    re.compile(rf"(?:\+|00)?{_D}(?:{_SEP}{_D}){{8,}}"),
]


def mask(text: str) -> str:
    for p in PATTERNS:
        text = p.sub(MASK, text)
    return text


def has_pii(text: str) -> bool:
    t = normalize_digits(text)
    return any(p.search(t) for p in PATTERNS)
