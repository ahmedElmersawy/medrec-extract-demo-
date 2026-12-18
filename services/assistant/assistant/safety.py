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

from medrec.textcheck import (  # noqa: F401 - shared with the visit brief; re-exported here
    _MARKER,
    MAX_SENTENCE_CHARS,
    _ar,
    check_language,
    check_sentence,
    norm,
    numbers,
)

MAX_SENTENCES = 8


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
