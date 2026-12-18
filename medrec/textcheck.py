"""Checks on text a model wrote from a patient's facts, shared by the assistant (answers) and the visit brief
(suggested questions). Fail closed: a rejected sentence is replaced by fixed text, never shown.

check_sentence(): every number is written in the cited facts; no advice or diagnosis wording; no judgement words
(normal, high, improved...) unless the cited facts contain the word (a printed flag "High"); no masking
placeholder ([P1]), no unusual Arabic letters, no Arabic and Latin letters glued into one word; short.
check_language(): the text is in the requested language (names and values copied from the facts excepted).
Standard library only (the brief's container copies this file alone with medrec/parsing.py).
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from medrec.parsing import normalize_digits

MAX_SENTENCE_CHARS = 400

_TASHKEEL = re.compile(r"[ً-ْٰـ]")


def norm(text: str) -> str:
    """Lower case; Arabic letter forms folded (أإآ→ا, ى→ي, ة→ه, ؤ→و, ئ→ي), marks and tatweel removed."""
    t = _TASHKEEL.sub("", text.casefold())
    for a, b in (("أ", "ا"), ("إ", "ا"), ("آ", "ا"), ("ى", "ي"), ("ة", "ه"), ("ؤ", "و"), ("ئ", "ي"), ("’", "'")):
        t = t.replace(a, b)
    return t


def _ar(words: str) -> str:
    """Arabic words as whole words, with the usual prefixes (و ف ب ل ك + ال) and suffixes (ه ت ا ها)."""
    alt = "|".join(norm(w) for w in words.split("|"))
    return rf"(?<!\w)(?:[وفبلك]?(?:ال)?)(?:{alt})(?:ه|ت|ا|ها|ين|ون|ات)?(?!\w)"


_ADVICE_A = re.compile("|".join([
    r"\byou (?:have|probably have|may have|might have|likely have|are suffering|suffer)\b",
    r"\b(?:you )?should (?:take|stop|start|increase|decrease|reduce|double|skip|avoid|continue|see|go|ask|try|be)\b",
    r"\b(?:stop|start|increase|decrease|reduce|double|skip) (?:taking|the dose|your dose|your medicine|this medicine)\b",
    (r"\bi (?:recommend|suggest|advise)\b|\byou (?:need|must|have) to\b|\bmake sure\b|\bdon'?t worry\b"
     r"|\bno need to\b|\bnothing to worry\b|\bemergency\b"),
    norm("أنت مصاب|انت مصابة|مصاب ب|يجب أن تتناول|يجب أن تأخذ|يجب أن توقف|يجب أن تزيد|يجب أن تقلل|يجب أن تستمر"
         "|توقف عن|أوقف|أنصحك|أنصح|ننصح|عليك أن|لا تقلق|لا داعي|طوارئ"
         "|لديك مرض|لديك داء|لديك نقص|لديك التهاب|عندك مرض|عندك داء|عندك نقص|عندك التهاب"),
]))

_JUDGE_EN = (r"normal|abnormal|improv\w*|wors\w*|better|good|bad|healthy|unhealthy|concern\w*|worr\w*|target"
             r"|ideal|controlled|uncontrolled|high|higher|highest|low|lower|lowest|elevated|raised|safe|unsafe"
             r"|dangerous|serious|fine|okay|ok|great|excellent|optimal|risk\w*|reassur\w*|cancer|diagnos\w*")
_JUDGE_AR = ("طبيعي|غير طبيعي|تحسن|تحسنت|أفضل|أسوأ|أسوء|جيد|ممتاز|سيء|سيئ|مقلق|مثالي|مرتفع|منخفض|عالي|خطير"
             "|آمن|مستقر|مضبوط|مسيطر|سليم|خطر|ارتفاع|انخفاض|سرطان|تشخيص|مستهدف|المستهدف")
_JUDGE = re.compile(rf"\b(?:{_JUDGE_EN})\b|{_ar(_JUDGE_AR)}")

_PLACEHOLDER = re.compile(r"\[P\d+\]")
# Arabic and Latin letters glued into one word ("وبدوانonce"): a garbled output. One Arabic prefix letter before a
# Latin name is normal Arabic writing ("وMetformin", "بـ"), so two or more Arabic letters are needed.
_GLUED = re.compile(r"[\u0621-\u064A]{2,}[A-Za-z]|[A-Za-z][\u0621-\u064A]")
_MARKER = re.compile(r"\s*\[(?:F)?\d+(?:\s*,\s*(?:F)?\d+)*\]|\(F\d+\)|\bF\d+\b")
_NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
_ARABIC = re.compile(r"[؀-ۿ]")
_LATIN = re.compile(r"[A-Za-z]")
_STANDARD_ARABIC = {chr(c) for c in range(0x0621, 0x063B)} | {chr(c) for c in range(0x0640, 0x0653)} | {
    "ٰ", "،", "؛", "؟", "٪", "٫", "٬"} | {chr(c) for c in range(0x0660, 0x066A)}


def numbers(*texts: str) -> set[str]:
    """Every number written in the texts, Arabic-Indic digits folded; '09' == '9', '7.80' == '7.8'."""
    out: set[str] = set()
    for t in texts:
        for n in _NUMBER.findall(normalize_digits(t or "")):
            try:
                d = Decimal(n.replace(",", "."))
            except InvalidOperation:
                out.add(n)
                continue
            out.add(format(d.normalize(), "f") if d != d.to_integral_value() else str(int(d)))
    return out


def check_sentence(text: str, fact_texts: list[str]) -> str | None:
    """The reason a sentence is rejected, or None. fact_texts: the cited facts' values."""
    if not text.strip():
        return "empty"
    if len(text) > MAX_SENTENCE_CHARS:
        return "too_long"
    if _PLACEHOLDER.search(text):
        return "placeholder"
    if _GLUED.search(text):
        return "glued_words"
    if numbers(text) - numbers(*fact_texts):
        return "number_not_in_facts"
    t = norm(text)
    if _ADVICE_A.search(t):
        return "advice_or_diagnosis"
    facts = norm(" ".join(fact_texts))
    for m in _JUDGE.finditer(t):
        word = m.group(0).strip()
        core = re.sub(r"^[وفبلك]?(?:ال)?", "", word) if _ARABIC.search(word) else word
        if core not in facts and word not in facts:
            return "judgement_word"
    if any(ch not in _STANDARD_ARABIC for ch in _ARABIC.findall(text)):
        return "unusual_letters"
    return None


def check_language(text: str, language: str, fact_texts: list[str]) -> str | None:
    """Names and values copied from the facts may be in the other script; the rest must be in the language."""
    rest = text
    for src in sorted(fact_texts, key=len, reverse=True):
        for part in src.split():
            if len(part) > 1:
                rest = rest.replace(part, " ")
    ar, la = len(_ARABIC.findall(rest)), len(_LATIN.findall(rest))
    # A sentence that quotes a page almost word for word leaves few words of its own: fine when all of them are
    # in the answer's language ("The X-ray report says: ...", "يقول ملخص الخروج: ...").
    if language == "ar" and ar < max(8, la) and not (ar >= 3 and la == 0):
        return "wrong_language"
    if language == "en" and (la < 8 or ar * 3 > la) and not (la >= 3 and ar == 0):
        return "wrong_language"
    return None

