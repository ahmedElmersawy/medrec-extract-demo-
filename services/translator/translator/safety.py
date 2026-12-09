"""Checks on every piece of AI-written text before it reaches a patient. Fail closed: a text that
fails any check is dropped and the item is shown without an AI explanation.

Checks:
- numbers: the AI text may not contain any number, except numbers that are part of the item's own
  printed name (e.g. "Vitamin B12", "HbA1c"). Values, ranges and doses only ever come from the report.
- language: the text must be written in the requested language's script.
- advice / diagnosis: phrases that tell the patient what they have or what to do about treatment.
- letters: Arabic text may use only standard Arabic letters (garbled output is dropped).
- length: short, plain explanations only.
"""

from __future__ import annotations

import re

from translator.facts import digits_in

MAX_CHARS = 600

# Diagnosis, treatment and dosing language. Kept deliberately broad: a false positive only means the
# item is shown without an AI explanation, which is safe.
_BANNED_EN = re.compile(
    r"\byou (?:have|probably have|may have|might have|likely have|are suffering|suffer)\b"
    r"|\bdiagnos\w*|\bconfirms?\b|\brules? out\b"
    r"|\b(?:you )?should (?:take|stop|start|increase|decrease|reduce|double|skip|avoid taking)\b"
    r"|\b(?:stop|start|increase|decrease|reduce|double|skip) (?:taking|the dose|your dose|your medicine|this medicine)\b"
    r"|\bdos(?:e|es|age|ing)\b|\b\d+\s*(?:mg|mcg|µg|ml|g|iu|units?)\b"
    r"|\bno need to see\b|\bnothing to worry\b|\bnot serious\b|\bdangerous\b|\bemergency\b|\bcancer\b",
    re.I,
)
_BANNED_AR = re.compile(
    r"لديك (?:مرض|داء|نقص|التهاب|سرطان)|أنت مصاب|انت مصاب|مصاب ب|تشخيص|يؤكد|"
    r"يجب (?:أن|ان) (?:تتناول|تأخذ|توقف|تزيد|تقلل)|توقف عن|أوقف|اوقف|جرعة|الجرعة|"
    r"لا داعي|لا تقلق|غير خطير|خطير|طوارئ|سرطان"
)
_ARABIC = re.compile(r"[؀-ۿ]")
_LATIN = re.compile(r"[A-Za-z]")
# Letters from the Arabic Unicode block that are not used in Modern Standard Arabic (Persian/Urdu/other
# letters). A model writing them is producing garbled Arabic (seen in testing: "صڭة").
_ODD_ARABIC = re.compile(r"[\u0600-\u06FF]")
_STANDARD_ARABIC = set(chr(c) for c in range(0x0621, 0x063B)) | set(chr(c) for c in range(0x0640, 0x0653)) | {
    "\u0670", "\u060C", "\u061B", "\u061F", "\u066A", "\u066B", "\u066C"} | set(chr(c) for c in range(0x0660, 0x066A))


def check_text(text: str | None, language: str, *, item_texts: tuple[str | None, ...]) -> str | None:
    """Return the reason the text is rejected, or None when it passes."""
    if text is None or not text.strip():
        return "empty"
    if len(text) > MAX_CHARS:
        return "too_long"
    allowed = digits_in(*item_texts)
    extra = digits_in(text) - allowed
    if extra:
        return "contains_numbers"
    if _BANNED_EN.search(text) or _BANNED_AR.search(text):
        return "advice_or_diagnosis"
    if any(ch not in _STANDARD_ARABIC for ch in _ODD_ARABIC.findall(text)):
        return "unusual_letters"
    # The item's own printed name may be in the other script (an Arabic test name in an English answer).
    rest = text
    for src in item_texts:
        if src:
            rest = rest.replace(src, " ")
    ar, la = len(_ARABIC.findall(rest)), len(_LATIN.findall(rest))
    if language == "ar" and ar < max(8, la):
        return "wrong_language"
    if language == "en" and (la < 8 or ar * 3 > la):
        return "wrong_language"
    return None
