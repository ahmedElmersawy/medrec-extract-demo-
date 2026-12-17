"""What kind of question is this? Decided by code, before any model, in Arabic and English.

The chat (assistant/chat.py) asks in this order, after the urgent and someone-else checks:
- small talk: a greeting, thanks, goodbye, or "what can you do?" -> a fixed reply (no model, no record needed);
- admin: book an appointment, renew a prescription, message my doctor -> a fixed reply (the app cannot do it);
- needs a doctor: "is my HbA1c normal?", "should I stop metformin?", "what do I have?", side effects -> a fixed
  sentence that names who can answer (doctor or pharmacist), plus what the documents say about the test or
  medicine named, written by code and cited (answer_type needs_doctor);
- summary: "give me a brief of my record" -> the record summary (assistant/summary.py);
- images: "show me my X-ray" -> the imaging reports in the record, cited, and a note that the app explains the
  written report, not the pictures;
- chart: "graph my HbA1c", "how has my LDL changed?" -> the results of that test as a chart (points chosen by
  code), with one code-written sentence per result;
- anything else -> the model, from the numbered facts (the usual path).
A question that is not clearly one of these goes to the model: the model's answer is still checked sentence by
sentence, so a miss here costs nothing in safety.
"""

from __future__ import annotations

import re

from assistant.safety import _ar, norm
from assistant.schemas import InRecord, InTest
from medrec.catalog import default_catalog, normalize_name

# ---------- small talk ----------

_GREETING = re.compile(
    r"^(?:hi|hello|hey|hiya|good (?:morning|afternoon|evening|day)|greetings|salam|salaam|assalamu? ?alaikum"
    r"|مرحبا|مرحبًا|اهلا|أهلا|اهلين|هلا|السلام عليكم|سلام عليكم|سلام|صباح الخير|مساء الخير|هاي)"
    r"(?:\s+(?:there|again|assistant|يا\s*\S+))?"
    r"(?:[\s,،!.]*(?:how are you(?: doing)?|how'?s it going|كيف حالك|كيفك|شلونك|كيف الحال|وش اخبارك))?[\s,،!.?؟]*$")
_THANKS = re.compile(
    r"^(?:(?:ok(?:ay)?|great|perfect|cool|nice|good)[\s,!.]*)?(?:thanks?(?: you)?(?: (?:so|very) much)?|thx|ty|cheers"
    r"|much appreciated|شكرا|شكرًا|شكرا لك|شكرا جزيلا|مشكور|مشكوره|يعطيك العافيه|يعطيك العافية|جزاك الله خير"
    r"|تسلم)[\s,،!.]*(?:a lot|lots)?[\s,،!.]*$")
_BYE = re.compile(r"^(?:bye|goodbye|good bye|see you|see ya|that'?s all|that is all|مع السلامه|مع السلامة"
                  r"|الى اللقاء|إلى اللقاء|باي)[\s,،!.]*$")
_CAPABILITIES = re.compile(
    r"\bwhat (?:can|do) you (?:do|help with|know)\b|\bhow (?:can|do) you help\b|\bwho are you\b|\bwhat are you\b"
    r"|\bwhat can i ask\b|\bhow does this (?:work|app work)\b|\bhow do i use (?:this|you)\b|^help[\s!.?]*$"
    r"|ماذا تستطيع|ماذا يمكنك|وش تقدر|ايش تقدر|شو بتقدر|من انت|من أنت|مين انت|كيف تساعدني|كيف استخدم|ماذا اسال"
    r"|ماذا أسأل|^مساعده[\s!.?؟]*$|^مساعدة[\s!.?؟]*$")

# ---------- admin (things the app does not do) ----------

_ADMIN = re.compile(
    r"\b(?:book|make|schedule|reschedule|cancel|change) (?:an? |my )?(?:appointment|visit|consultation)\b"
    r"|\b(?:refill|renew|reorder|order more)\b.{0,30}\b(?:prescription|medicine|medication|pills?|tablets?)\b"
    r"|\b(?:message|email|e-mail|call|contact|text|reach) (?:my |the )?(?:doctor|physician|nurse|clinic|gp)\b"
    r"|\bsend (?:this|it|my (?:record|results?|report))\b.{0,30}\bto\b"
    r"|احجز|حجز موعد|الغاء موعد|إلغاء موعد|تغيير موعد|جدد الوصفه|جدد الوصفة|تجديد الوصفه|تجديد الوصفة|تواصل مع الطبيب"
    r"|اتصل بالطبيب|راسل الطبيب|ارسل للطبيب|أرسل للطبيب")

# ---------- needs a doctor ----------

_INTERPRET = re.compile("|".join([
    (r"\b(?:is|are|was|were) (?:my|this|that|it|these|those)\b.{0,40}\b(?:normal|abnormal|dangerous|serious"
     r"|good|bad|ok|okay|healthy|worrying|concerning|high|low|safe|fine|better|worse|under control|controlled)\b"),
    r"\bwhat does\b.{0,50}\bmean\b|\bshould i (?:worry|be worried)\b|\bam i (?:ok|okay|healthy|fine|in danger|at risk)\b",
    r"\bhow (?:bad|serious|good) is\b|\bis (?:it|that|this) (?:bad|serious|good|normal|ok|okay)\b",
    r"تحت السيطره|ما معنى نتيجه|ماذا تعني نتيجه|ماذا تعني|ما معنى|هل اقلق",
    rf"(?:هل|هو|هي|نتيجتي|النتيجه|التحليل|هذا|هذه)\b.{{0,40}}{_ar('طبيعي|خطير|جيد|سيء|سيئ|مقلق|سليم|مرتفع|منخفض|عالي|أفضل|أسوأ')}",
]))
_DIAGNOSIS = re.compile(
    r"\bdiagnos\w*|\bwhat (?:disease|illness|condition) do i have\b|\bwhat'?s wrong with me\b|\bwhat is wrong with me\b"
    r"|\bam i (?:sick|ill)\b|\bdo i have (?:cancer|diabetes|an? \w+)\b|تشخيص|شو عندي|ايش عندي|وش عندي|ما هو مرضي"
    r"|ما مرضي|هل انا مريض|هل أنا مريض|هل عندي")
_SIDE_EFFECTS = re.compile(
    r"\bside[- ]?effects?\b|\binteract\w*\b|\b(?:can|may) i (?:take|mix|combine)\b.{0,40}\b(?:with|and)\b"
    r"|\b(?:with|and) (?:alcohol|grapefruit)\b|(?:ال)?(?:اعراض|اثار) (?:ال)?جانبيه|تداخل")


# Questions for a doctor that safety.asks_for_advice() does not hold (it guards the model; these add the cases where
# the record has facts the model would happily quote without saying that only a doctor can answer).
_DOCTOR_EXTRA = re.compile(
    r"\bdo i need\b|\bwill i (?:need|get|have|die)\b|\bdoes\b.{0,40}\bmean (?:i|that i)\b"
    r"|\bis (?:it|this|that|the \w+(?: \w+)?|my \w+(?: \w+)?) (?:cancer|malignant|benign|serious|curable)\b"
    r"|\bprognosis\b|\bhow long (?:will|do) i\b|هل احتاج|هل أحتاج|هل سأحتاج|هل هو سرطان|هل هي سرطان|هل هذا سرطان")


def needs_doctor(question: str) -> bool:
    """Side effects, interactions, "do I need surgery?", "is it cancer?" (asks_for_advice covers the rest)."""
    q = norm(question)
    return bool(_DOCTOR_EXTRA.search(q) or _SIDE_EFFECTS.search(q))


def needs_doctor_kind(question: str) -> str:
    """For a question safety.asks_for_advice() caught: interpret (what a result means), diagnosis, side_effects
    (side effects and medicine interactions: also a pharmacist) or treatment (doses, starting, stopping)."""
    q = norm(question)
    if _SIDE_EFFECTS.search(q):
        return "side_effects"
    if _DIAGNOSIS.search(q):
        return "diagnosis"
    if _INTERPRET.search(q):
        return "interpret"
    return "treatment"


# ---------- record questions answered by code ----------

_SUMMARY = re.compile(
    r"\b(?:summar(?:y|i[sz]e)|brief|briefing|overview|recap|rundown|snapshot)\b"
    r"|\btell me about (?:my|me)\b|\bwhat(?:'s| is) in my (?:record|file|documents)\b"
    r"|\b(?:my|the) (?:whole|full|entire) (?:record|history|file)\b|\bmy (?:health|medical) (?:history|record)\b"
    r"|\bwhat do (?:you|my documents) (?:know|say) about me\b|\bhow am i doing\b"
    r"|ملخص|لخص|خلاصه|خلاصة|نبذه|نبذة|موجز|ماذا يوجد في سجلي|ايش في سجلي|وش في سجلي|شو في سجلي|ما في سجلي"
    r"|سجلي الطبي|تاريخي المرضي|تاريخي الطبي")
_CHART = re.compile(
    r"\b(?:graph|chart|plot|trend|trends|trending|over time|over the (?:years|months|last))\b"
    r"|\b(?:show|list|give) me (?:all )?(?:my )?.{0,30}\b(?:results|readings|values|history)\b"
    r"|\b(?:history|all) of my\b|\bhow (?:has|have|did)\b.{0,40}\bchanged?\b|\bchanges? in my\b"
    r"|رسم بياني|رسم|منحنى|مخطط|جراف|كيف تغير|كيف تغيرت|تطور|تغير|على مر|خلال السنوات|كل نتائج|جميع نتائج")
_IMAGE_WORDS = (r"x-?rays?|xray|scans?|mri|ct|cat scan|ultrasound|sonogram|echo|echocardiogram|mammogram|images?"
                r"|pictures?|photos?|films?|dicom")
_IMAGES = re.compile(
    rf"\b(?:show|see|view|open|display|look at|send|download|get)\b.{{0,30}}\b(?:{_IMAGE_WORDS})\b"
    rf"|\b(?:images?|pictures?|photos?|films?|dicom)\b.{{0,30}}\b(?:of|from)\b.{{0,20}}\b(?:{_IMAGE_WORDS})\b"
    r"|صوره الاشعه|صور الاشعه|صورة الأشعة|صور الأشعة|اعرض الاشعه|اعرض الأشعة|افتح الاشعه|افتح الأشعة|صور الرنين|صوره الرنين")
_REPORT_WORDS = re.compile(r"\b(?:report|reports|result|results|say|says|said|show|showed|find|found|findings"
                           r"|impression|conclusion)\b|تقرير|نتيجه|نتائج|اظهر|أظهر|يقول")


def small_talk(question: str) -> str | None:
    q = norm(question).strip()
    for kind, rx in (("greeting", _GREETING), ("thanks", _THANKS), ("goodbye", _BYE)):
        if rx.search(q):
            return kind
    if _CAPABILITIES.search(q):
        return "capabilities"
    return None


def admin(question: str) -> bool:
    return bool(_ADMIN.search(norm(question)))


def summary(question: str) -> bool:
    return bool(_SUMMARY.search(norm(question)))


def images(question: str) -> bool:
    """Asks to see the pictures themselves ("show me my X-ray"), not what the report says ("what did my X-ray
    show?")."""
    q = norm(question)
    if not _IMAGES.search(q):
        return False
    pictures = re.search(r"\b(?:images?|pictures?|photos?|films?|dicom)\b|صور", q)
    return bool(pictures) or not re.search(r"\bwhat\b|ماذا|ما هي|ايش|وش", q) and not _REPORT_WORDS.search(
        re.sub(r"^\s*(?:show|see|view|open|display)\b", "", q))


def chart(question: str) -> bool:
    return bool(_CHART.search(norm(question)))


# ---------- naming tests and medicines ----------

# Words that do not name a test on their own ("blood" in "blood pressure", "total" in "total cholesterol").
_GENERIC = {"blood", "serum", "plasma", "total", "fasting", "random", "urine", "level", "levels", "test", "count",
            "vitamin", "free", "direct", "indirect", "calc", "calculated", "ratio", "my", "the", "of", "and", "دم",
            "مستوى", "تحليل", "نسبه", "فيتامين", "كلي", "صائم"}
# Everyday names of a few tests (the catalogue holds the lab names).
_EVERYDAY = {"hba1c": ["a1c", "sugar average", "average sugar", "السكر التراكمي", "التراكمي", "سكر تراكمي"],
             "glucose_fasting": ["sugar", "blood sugar", "glucose", "السكر", "سكر"],
             "ldl": ["bad cholesterol", "الكوليسترول الضار"], "hdl": ["good cholesterol", "الكوليسترول النافع"],
             "creatinine": ["kidney"], "egfr": ["kidney function", "gfr"], "tsh": ["thyroid", "الغدة الدرقية", "الغده الدرقيه"],
             "vitamin_d": ["vitamin d", "vit d", "فيتامين د", "فيتامين دال"], "hemoglobin": ["haemoglobin", "hb"]}


_ARABIC_RUN = re.compile(r"[\u0600-\u06FF][\u0600-\u06FF\s]*[\u0600-\u06FF]|[\u0600-\u06FF]")
_LATIN_RUN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 \-/.%]*[A-Za-z0-9]")


def _parts(name: str) -> list[str]:
    """A printed name and its pieces: "السكر التراكمي HbA1c" -> also "السكر التراكمي" and "HbA1c"; "Vitamin D,
    25-Hydroxy" -> also "Vitamin D"."""
    out = [name, re.split(r"[,(]", name)[0].strip()]
    if _ARABIC_RUN.search(name) and _LATIN_RUN.search(name):
        out += [m.group(0) for m in _ARABIC_RUN.finditer(name)] + [m.group(0) for m in _LATIN_RUN.finditer(name)]
    return [x for x in dict.fromkeys(out) if x]


def _phrases(t: InTest) -> list[str]:
    cat = default_catalog()
    names = [p for n in [t.name, *t.other_names] for p in _parts(n)]
    keys = {k for n in names for k in cat.candidates(n)}
    out = list(names)
    for syn, ks in cat._synonyms.items():  # the catalogue's other names for the same test
        if ks & keys:
            out.append(syn)
    for k in keys:
        out += _EVERYDAY.get(k, [])
    return out


def _in(phrase: str, q: str) -> bool:
    p = normalize_name(phrase)
    return bool(p) and bool(re.search(rf"(?<!\w)(?:[وبل]?){re.escape(p)}(?!\w)", q))


def tests_named(question: str, record: InRecord) -> list[InTest]:
    """The record's tests the question names: by a full name (any catalogue synonym, everyday names too), else by
    a name's first specific word ("LDL" for "LDL cholesterol"). The longest matches win: "HDL cholesterol" does not
    also pick "Total cholesterol"."""
    q = normalize_name(question)
    full = [(t, max(len(normalize_name(p)) for p in _phrases(t) if _in(p, q)))
            for t in record.tests if any(_in(p, q) for p in _phrases(t))]
    if full:
        best = max(n for _, n in full)
        return [t for t, n in full if n == best]
    words = []
    for t in record.tests:
        first = [w for w in normalize_name(t.name).split() if w not in _GENERIC and len(w) >= 2]
        if first and _in(first[0], q):
            words.append(t)
    return words


def medicines_named(question: str, record: InRecord) -> list:
    q = normalize_name(question)
    out = []
    for m in record.medications:
        for n in [m.name, *m.other_names]:
            head = next((w for w in normalize_name(n).split() if len(w) >= 4 and not w.isdigit()), None)
            if head and _in(head, q):
                out.append(m)
                break
    return out


def vitals_named(question: str, record: InRecord) -> list:
    q = normalize_name(question)
    out = []
    bp = re.search(r"blood pressure|\bbp\b|ضغط الدم|الضغط|ضغط", q)
    for v in record.vitals:
        n = normalize_name(v.name)
        if _in(v.name, q) or (bp and "pressure" in n) or (re.search(r"weight|وزن", q) and "weight" in n) \
                or (re.search(r"pulse|heart rate|نبض", q) and ("heart" in n or "pulse" in n)):
            out.append(v)
    return out
