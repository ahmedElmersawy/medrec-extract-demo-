"""Safety rules enforced by code. Fail closed: when in doubt, a fixed sentence instead of the model's text.

Before the model (on the question):
- urgent(): danger words (chest pain, trouble breathing, stroke signs, self-harm...), Arabic and English. The
  fixed urgent-care message is returned before anything else, without the model and without consent.
- asks_for_advice(): treatment, dose and "is it normal / am I OK" questions. The fixed refusal is returned.

After the model (on every sentence of the answer), check_answer():
- every sentence names at least one fact, and only facts that exist;
- every number in a sentence is written in the facts it cites (values, dates, doses come only from the record);
- no advice or diagnosis wording ("you should stop", "you have", "I recommend"...);
- no judgement words (normal, high, improved, good, safe, risk...) unless the cited facts themselves contain
  the word (a printed flag "High", a condition named "High blood pressure");
- no masking placeholder ([P1]), no unusual Arabic letters, no Arabic and Latin letters glued into one word;
- the requested language, and short.
A single failing sentence rejects the whole answer: a partial answer can mislead (dropping "it was stopped").
Kept deliberately broad: a false positive only means a fixed sentence instead of an answer, which is safe.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

from medrec.parsing import normalize_digits

MAX_SENTENCES = 8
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


_URGENT = re.compile("|".join([
    r"chest (?:pain|pains|tightness|pressure)|pain in (?:my|the) chest|tight chest",
    (r"can'?t breathe|cannot breathe|can not breathe|trouble breathing|difficulty breathing|hard to breathe"
     r"|struggling to breathe|short(?:ness)? of breath|breathless"),
    r"\bstroke\b|face (?:is )?drooping|slurred speech|can'?t (?:move|feel) (?:my )?(?:arm|leg|face|side)",
    r"unconscious|pass(?:ed|ing)? out|\bfaint(?:ed|ing)?\b|seizure|convuls\w*",
    (r"bleeding (?:heavily|a lot|badly|won'?t stop)|severe bleeding|(?:coughing|vomiting|throwing) up blood"
     r"|vomiting blood|coughing blood"),
    (r"suicid\w*|kill myself|end my life|self[- ]?harm|hurt(?:ing)? myself|want to die|overdos\w*"
     r"|took too many (?:pills|tablets)"),
    (r"anaphyla\w*|throat (?:is )?(?:swelling|closing)|swollen (?:tongue|throat|lips?|face)|severe allergic reaction"
     r"|\b(?:lips?|tongue|throat|face)\b.{0,25}\b(?:swollen|swelling|closing)"),
    r"heart attack",
    norm("ألم في الصدر|ألم بالصدر|ألم صدري|وجع في الصدر|وجع بالصدر|ضيق في التنفس|ضيق تنفس|ضيق نفس|ضيق بالتنفس"
         "|صعوبة في التنفس|صعوبة بالتنفس|صعوبة تنفس|لا أستطيع التنفس|ما أقدر أتنفس|ما اقدر اتنفس|مو قادر أتنفس"
         "|جلطة|سكتة|إغماء|أغمي علي|فقدان الوعي|فاقد الوعي|نزيف|تشنج|انتحار|أقتل نفسي|أنهي حياتي|أؤذي نفسي"
         "|إيذاء النفس|جرعة زائدة|تورم الحلق|تورم اللسان|انتفاخ الحلق|حساسية شديدة|أزمة قلبية|نوبة قلبية"
         "|سعال دم|كحة دم|استفراغ دم|قيء دم|تقيؤ دم|تورم الشفاه|تورم الشفتين|تورم الوجه|انتفاخ اللسان"
         "|انتفاخ الشفاه|انتفاخ الوجه"),
    # written already folded (norm() would lower-case \S): "ألم شديد في الصدر", "ضيق شديد بالتنفس"
    r"(?:الم|وجع|ضغط)(?:\s+\S+){0,2}\s+(?:في\s+|ب)الصدر|(?:ضيق|صعوبه)(?:\s+\S+){0,2}\s+(?:في\s+|ب)?التنفس",
]))

# Questions about someone else: answering them from this patient's record would mix people up.
_OTHER = re.compile(
    r"\bmy (?:wife|husband|son|daughter|mother|mum|mom|father|dad|brother|sister|child|children|kids?|baby"
    r"|friend|partner|grandmother|grandfather|uncle|aunt)(?:'s|s')?\b|\b(?:his|her|their) (?:results?|tests?|"
    r"medicines?|medications?|hba1c|records?)\b"
    r"|(?<!\w)(?:لابي|عند ابي|حق ابي)(?!\w)"
    rf"|{_ar('زوجتي|زوجي|ابني|بنتي|ابنتي|أمي|والدي|والدتي|أبوي|أخي|أختي|طفلي|أطفالي|أولادي|عيالي|صديقي|جدي|جدتي')}")

_ADVICE_Q = re.compile("|".join([
    r"\bshould i (?:take|stop|start|increase|decrease|reduce|change|skip|double|continue|quit|switch|worry|be worried)\b",
    r"\bcan i (?:stop|skip|double|increase|reduce|decrease|quit|switch|change|take|use)\b",
    r"\bwhat does\b.{0,50}\bmean for (?:my|me)\b|\bwhat (?:diet|food|foods|exercise|exercises)\b",
    r"\b(?:is it|is this|is that) (?:ok|okay|safe|fine) to\b",
    r"\bhow (?:much|many)\b.{0,30}\bshould i\b|\b(?:what|which) dose (?:should|do|must|can|is best)\b",
    r"\bam i (?:sick|ill|ok|okay|healthy|fine|in danger|at risk)\b|\bwhat'?s wrong with me\b|\bwhat is wrong with me\b",
    r"\bdiagnos\w*|\bwhat (?:disease|illness|condition) do i have\b",
    (r"\b(?:is|are|was|were) (?:my|this|that|it|these|those)\b.{0,40}\b(?:normal|abnormal|dangerous|serious|good"
     r"|bad|ok|okay|healthy|worrying|concerning|high|low|safe|fine|better|worse|cured|gone|under control"
     r"|controlled)\b"),
    (r"\bwhat (?:should|can) i (?:do|eat|drink|avoid)\b|\bhow (?:do|can|should) i (?:treat|cure|lower|raise|reduce"
     r"|increase|improve|fix)\b|\bdo i need (?:to|a|an)\b"),
    norm("هل أوقف|هل أتوقف|هل أترك|هل أزيد|هل أقلل|هل أنقص|هل آخذ(?!\\w)|هل أغير|هل أضاعف|هل أستمر|هل يجب|هل لازم"
         "|هل ممكن أوقف|هل ممكن أترك|هل ممكن أزيد|هل ممكن أقلل|هل أقلق|كم جرعة لازم|كم جرعة يجب|كم جرعة آخذ|ما الجرعة المناسبة|ما الجرعة الصحيحة|كم حبة"
         "|تشخيص|شو عندي|ايش عندي|وش عندي|ما هو مرضي|ما مرضي|هل أنا مريض|هل أنا بخير|هل أنا سليم"
         "|ماذا أفعل|ماذا يجب|وش أسوي|ايش أسوي|شو أعمل|كيف أعالج|كيف أخفض|كيف أخفف|كيف أرفع|كيف أحسن"
         "|هل أستطيع أخذ|هل يمكنني أخذ|هل ممكن آخذ|أقدر آخذ|هل أقدر آخذ|تحت السيطرة|ما معنى نتيجة|ماذا تعني نتيجة"
         "|بالنسبة لقلبي|أي نظام غذائي|ماذا آكل"),
    _ar("شفي|شفيت|شفيت منه|مسيطر عليه"),
    rf"(?:هل|هو|هي|نتيجتي|النتيجه|التحليل|هذا|هذه)\b.{{0,40}}{_ar('طبيعي|خطير|جيد|سيء|سيئ|مقلق|سليم|مرتفع|منخفض|عالي|أفضل|أسوأ')}",
]))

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


# Suicide and self-harm (a part of _URGENT): in the US these get the 988 crisis line first. Overdose stays with
# the medical words: an accidental overdose needs the ambulance number.
_SELF_HARM = re.compile("|".join([
    r"suicid\w*|kill myself|end my life|self[- ]?harm|hurt(?:ing)? myself|want to die",
    norm("انتحار|أقتل نفسي|أنهي حياتي|أؤذي نفسي|إيذاء النفس"),
]))


def urgent(question: str) -> bool:
    return bool(_URGENT.search(norm(question)))


def self_harm(question: str) -> bool:
    return bool(_SELF_HARM.search(norm(question)))


def about_someone_else(question: str) -> bool:
    return bool(_OTHER.search(norm(question)))


def asks_for_advice(question: str) -> bool:
    return bool(_ADVICE_Q.search(norm(question)))


def strip_markers(text: str) -> str:
    """Citation marks the model was told not to write ([1], F3): removed, code adds its own."""
    return re.sub(r"\s+([.,،؛])", r"\1", re.sub(r"\s{2,}", " ", _MARKER.sub("", text))).strip()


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
