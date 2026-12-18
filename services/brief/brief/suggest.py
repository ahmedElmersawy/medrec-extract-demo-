"""3 to 4 questions the patient could ask the doctor, built from the facts already on the brief (decision D139).

Two writers:
- code (always available): fixed sentences filled from the facts: a result with a printed flag, a change between
  two results, a medicine the patient has not confirmed, then general questions;
- a model (optional, off by default): writes questions from the same facts. It sees only the facts on the brief
  (tests, medicines, allergies, conditions) and the patient's reason for the visit with names and numbers masked.
  Every question is checked by code (medrec.textcheck): it must be a question, cite facts that exist, contain only
  numbers written in those facts, no judgement or diagnosis words unless the facts contain them, and be in the
  requested language. A failing question is dropped; code questions fill the gap. Never fatal.

The suggestions are a draft: the app shows them, the patient keeps, edits or removes them, and the final PDF is
made with the approved ones only (patient.approved_suggestions). The preview PDF says it is not approved.
"""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from brief.config import Settings
from brief.labels import fmt_date
from brief.schemas import BriefContent, Suggestion
from medrec.deid import Pseudonymizer
from medrec.textcheck import check_language, check_sentence, norm

MIN_QUESTIONS = 3
MAX_QUESTIONS = 4
MAX_CHARS = 220


@dataclass
class Fact:
    id: str
    kind: str  # test | medicine | allergy | condition | reason
    text: str  # what the model sees (one line)
    values: list[str]  # what numbers and judgement words may come from


# model writer: (facts, language, n, patient's own questions) -> raw JSON text or None
Writer = Callable[[list[Fact], str, int, list[str]], "str | None"]


def _vu(value: str | None, unit: str | None) -> str:
    return f"{value} {unit}".strip() if unit and value else (value or "")


def _med(name: str, *parts: str | None) -> str:
    """Name plus dose and frequency, without repeating what the name already says ("Glucophage 1000 mg")."""
    low = name.casefold()
    return " ".join([name] + [x for x in parts if x and x.casefold() not in low])


def facts_from(c: BriefContent, pz: Pseudonymizer | None = None) -> list[Fact]:
    """The facts on the brief, numbered F1, F2... Only what the doctor sees on page 1 (and its allergies)."""
    out: list[Fact] = []

    def day(d: str | None) -> str:  # the date in the brief's language(s), so Arabic questions get Arabic months
        if not d:
            return "no date"
        en, ar = fmt_date(d, "en") or d, fmt_date(d, "ar") or d
        return {"en": en, "ar": ar}.get(c.language, f"{en} / {ar}")

    def add(kind: str, text: str, values: list[str]) -> None:
        out.append(Fact(f"F{len(out) + 1}", kind, text, [v for v in values if v]))

    p1 = c.page1
    for r in p1.tests:
        parts = [f"test: {r.name}", f"result {_vu(r.value, r.unit)} on {day(r.date)}"]
        if r.flag:
            parts.append(f'flag printed by the lab: "{r.flag}"')
        if r.reference_range:
            parts.append(f"range as printed: {r.reference_range}")
        if r.previous_value:
            parts.append(f"previous result {_vu(r.previous_value, r.unit)} on {day(r.previous_date)}")
        add("test", "; ".join(parts), [r.name, r.value or "", r.unit or "", r.date or "", r.flag or "",
                                       r.reference_range or "", r.previous_value or "", r.previous_date or "",
                                       fmt_date(r.date, "en") or "", fmt_date(r.previous_date, "en") or "",
                                       fmt_date(r.date, "ar") or "", fmt_date(r.previous_date, "ar") or ""])
    for m in p1.confirmed_medications:
        dose = " ".join(x for x in (m.dosage, m.frequency) if x)
        add("medicine", f"medicine the patient takes now: {_med(m.name, m.dosage, m.frequency)}", [m.name, dose])
    for name in p1.other_medications:
        add("medicine", f"medicine the patient takes, not in any document: {name}", [name])
    for m in p1.unconfirmed_medications:
        dose = " ".join(x for x in (m.dosage, m.frequency) if x)
        add("medicine", f"medicine seen in documents, not confirmed by the patient: "
                        f"{_med(m.name, m.dosage, m.frequency)}",
            [m.name, dose, m.last_seen or ""])
    if c.allergies:
        add("allergy", f"allergies, as the patient typed them: {c.allergies.original}", [c.allergies.original])
    if c.conditions:
        add("condition", f"long-term conditions, as the patient typed them: {c.conditions.original}",
            [c.conditions.original])
    for r in p1.recorded:
        add(r.kind, f"{r.kind} in the documents: {r.name}", [r.name, r.details or ""])
    for x in c.patient_text:
        if x.field == "reason":
            text = pz.mask(x.original) if pz else x.original
            add("reason", f"reason for the visit, as the patient typed it: {text}", [x.original])
    return out


# ---------------- code questions ----------------

_Q = {
    "flag": (('My {name} was {value} on {date}, with the flag "{flag}" printed by the lab. What does this result '
             "mean for me?"),
             ("كانت نتيجة {name} لدي {value} بتاريخ {date}، وعليها العلامة «{flag}» من المختبر. ماذا تعني هذه "
             "النتيجة بالنسبة لي؟")),
    "change": ("My {name} went from {prev} on {pdate} to {value} on {date}. What does this change mean for me?",
               ("تغيّرت نتيجة {name} لدي من {prev} بتاريخ {pdate} إلى {value} بتاريخ {date}. ماذا يعني هذا التغيّر "
               "بالنسبة لي؟")),
    # No "should" / "يجب" (the brief's wording rule): the patient asks what the doctor wants.
    "unconfirmed": (("My documents list {med}, but I have not confirmed that I take it now. Is it still part of my "
                     "treatment?"),
                    "تذكر مستنداتي دواء {med}، ولم أؤكّد أني أتناوله الآن. هل ما زال جزءًا من علاجي؟"),
    "keep": ("Do you want me to keep taking {med} as I take it now?",
             "هل تريد أن أستمر في تناول {med} كما أتناوله الآن؟"),
    "follow_up": ("Which of my tests do you want to repeat, and when?", "أيّ فحوصاتي تريد إعادتها، ومتى؟"),
    "next_visit": ("What do you want me to watch for before my next visit?",
                   "ما الذي تريد أن أنتبه له قبل زيارتي القادمة؟"),
    "changes": ("Do any of my medicines need to change?", "هل تحتاج أيّ من أدويتي إلى تغيير؟"),
}


def _texts(key: str, lang: str, **kw: str) -> tuple[str | None, str | None]:
    en, ar = _Q[key]

    def fill(tpl: str, lg: str) -> str:
        return tpl.format(**{k: (fmt_date(v, lg) or v if k in ("date", "pdate") else v) for k, v in kw.items()})

    return (fill(en, "en") if lang in ("en", "both") else None, fill(ar, "ar") if lang in ("ar", "both") else None)


def code_questions(c: BriefContent, lang: str, n: int = MAX_QUESTIONS, used: set[str] | None = None) -> list[Suggestion]:
    """Fixed sentences, most specific first. `used`: test or medicine names already asked about."""
    used = {x.casefold() for x in (used or set())}
    out: list[Suggestion] = []

    def add(key: str, about: str | None, **kw: str) -> None:
        if len(out) >= n or (about and about.casefold() in used):
            return
        en, ar = _texts(key, lang, **kw)
        out.append(Suggestion(en=en, ar=ar, source="code"))
        if about:
            used.add(about.casefold())

    p1 = c.page1
    for r in p1.tests:
        if r.flag and r.value:
            add("flag", r.name, name=r.name, value=_vu(r.value, r.unit), date=r.date or "", flag=r.flag)
    for r in p1.tests:
        if r.previous_value and r.value and r.date and r.previous_date:
            add("change", r.name, name=r.name, value=_vu(r.value, r.unit), date=r.date,
                prev=_vu(r.previous_value, r.unit), pdate=r.previous_date)
    for m in p1.unconfirmed_medications[:1]:
        add("unconfirmed", m.name, med=_med(m.name, m.dosage))
    for m in p1.confirmed_medications[:1]:
        add("keep", m.name, med=_med(m.name, m.dosage))
    if p1.tests:
        add("follow_up", None)
    if p1.confirmed_medications or p1.unconfirmed_medications or p1.other_medications:
        add("changes", None)
    add("next_visit", None)
    return out


# ---------------- model questions ----------------

PROMPT = """You help a patient prepare for a doctor visit. Below are facts copied from the patient's own documents \
and from what the patient typed, for the period {period}. Write {n} short questions the patient could ask the \
doctor about these facts.

Rules:
- Each question is asked by the patient, in the first person ("my", "I"), and ends with a question mark.
- Use only the facts below. Copy every number, date, unit, test name and medicine name exactly as written.
- Do not interpret. Never say or imply that a value is normal, abnormal, high, low, better, worse, good, bad, \
improved, controlled or serious, and never name a disease that is not in the facts. You may quote a flag exactly as \
printed, in quotation marks.
- Do not give advice or a diagnosis. Do not say what the patient has. Never use the word "should" (Arabic: \
"يجب"); ask what the doctor thinks instead, e.g. "What do you think about...", "Do you want me to...".
- Keep test names, medicine names and units exactly as written in the facts, in their original letters; never \
translate or explain them. Write dates as in the facts (English dates in English, Arabic dates in Arabic).
- Do not repeat the patient's own questions: {own}
- Prefer facts with a printed flag, a change between two results, and medicines the patient has not confirmed.
- One topic per question, short and plain; at most {chars} characters each.
- Keep every placeholder such as [P1] out of the questions.
{langs}

Facts:
{facts}

Reply with JSON only: {{"questions": [{{{fields}"facts": ["F1"]}}]}}"""

_LANG_RULE = {
    "en": ('- Write each question in English, in the field "en".', '"en": "...", '),
    "ar": (('- Write each question in Arabic (Modern Standard Arabic), in the field "ar". Medicine and test names '
           "may stay as written."), '"ar": "...", '),
    "both": (('- Write each question twice: in English in "en" and the same question in Arabic (Modern Standard '
             'Arabic) in "ar". Medicine and test names may stay as written.'), '"en": "...", "ar": "...", '),
}


def prompt(facts: list[Fact], lang: str, n: int, own: list[str], period: str) -> str:
    rule, fields = _LANG_RULE[lang]
    return PROMPT.format(period=period, n=n, own="; ".join(own) if own else "(none)", chars=MAX_CHARS, langs=rule,
                         facts="\n".join(f"{f.id}: {f.text}" for f in facts), fields=fields)


def gemini_writer(settings: Settings, period: str) -> Writer:
    key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else ""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.questions_model}:generateContent"

    def run(facts: list[Fact], lang: str, n: int, own: list[str]) -> str | None:
        if not key:
            return None
        props: dict = {"facts": {"type": "ARRAY", "items": {"type": "STRING"}}}
        need = ["facts"]
        for lg in (["en", "ar"] if lang == "both" else [lang]):
            props[lg] = {"type": "STRING"}
            need.append(lg)
        schema = {"type": "OBJECT", "properties": {"questions": {"type": "ARRAY", "items": {
            "type": "OBJECT", "properties": props, "required": need}}}, "required": ["questions"]}
        body = {"contents": [{"role": "user", "parts": [{"text": prompt(facts, lang, n, own, period)}]}],
                "generationConfig": {"temperature": 0.2, "maxOutputTokens": 2048,
                                     "responseMimeType": "application/json", "responseSchema": schema}}
        try:
            for attempt in (1, 2):  # one retry on a busy or rate-limited provider
                r = httpx.post(url, json=body, headers={"x-goog-api-key": key},
                               timeout=settings.questions_timeout_seconds)
                if r.status_code not in (429, 500, 503) or attempt == 2:
                    break
                time.sleep(1.5)
            r.raise_for_status()
            parts = r.json()["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except Exception:  # noqa: BLE001 - any failure: code questions
            return None

    return run


def mock_writer(facts: list[Fact], lang: str, n: int, own: list[str]) -> str:
    """Deterministic stand-in for tests and the demo: one valid question per test fact, then one with a number
    that is in no fact (which the checks must drop)."""
    qs = []
    for f in facts:
        if f.kind == "test":
            name = f.values[0]
            qs.append({"en": f"Can we talk about my {name} result?", "ar": f"هل يمكن أن نناقش نتيجة {name} لدي؟",
                       "facts": [f.id]})
    qs.append({"en": "Is my dose of 999 mg right?", "ar": "هل جرعتي 999 ملغ مناسبة؟", "facts": [facts[0].id]})
    return json.dumps({"questions": [{k: v for k, v in q.items() if k == "facts" or lang in (k, "both")}
                                     for q in qs]})


_ARABIC = re.compile(r"[؀-ۿ]")
# Beyond medrec.textcheck: the brief's own wording rule (no "should", no recommending) also binds the model.
_BRIEF_WORDS = re.compile(r"\bshould\b|\brecommend\w*|\bprescrib\w* me\b|يجب|ننصح|أنصح|ينصح", re.IGNORECASE)
# Records that touch these topics get fixed questions only, never model-written ones (safety research, D139).
SENSITIVE = re.compile(
    r"cancer|tumou?r|malignan|oncolog|carcinoma|lymphoma|leuka?emia|metasta|biops|\bhiv\b|aids\b|pregnan|gestation"
    r"|fetal|foetal|obstetric|antenatal|prenatal|depress|anxiety|psychiat|schizo|bipolar|suicid|self[- ]harm"
    r"|سرطان|ورم|أورام|خبيث|خزعة|الإيدز|نقص المناعة|حمل|حامل|جنين|اكتئاب|قلق|نفسي|انتحار", re.IGNORECASE)


def check_question(text: str, lang: str, fact_values: list[str]) -> str | None:
    """Why a model question is rejected, or None."""
    t = text.strip()
    if not t.endswith(("?", "؟")):
        return "not_a_question"
    if len(t) < 12 or len(t) > MAX_CHARS:
        return "length"
    if _BRIEF_WORDS.search(t):
        return "advice_wording"
    if why := check_sentence(t, fact_values):
        return why
    if lang == "en" and _ARABIC.search(t) and not any(_ARABIC.search(v) for v in fact_values):
        return "wrong_language"
    return check_language(t, lang, fact_values)


def model_questions(raw: str | None, facts: list[Fact], lang: str, own: list[str],
                    pz: Pseudonymizer | None = None, rejected: list[str] | None = None) -> list[Suggestion]:
    """The model's questions that pass every check (in its order, duplicates removed). `rejected` (optional)
    collects the reason codes of the dropped ones, for the evaluation tool; nothing is logged."""
    why: list[str] = rejected if rejected is not None else []
    if not raw:
        return []
    try:
        items = json.loads(raw)["questions"]
        assert isinstance(items, list)
    except Exception:  # noqa: BLE001 - not the JSON asked for
        why.append("bad_json")
        return []
    by_id = {f.id: f for f in facts}
    seen = {norm(q) for q in own}
    out: list[Suggestion] = []
    for it in items:
        if not isinstance(it, dict):
            why.append("not_an_object")
            continue
        ids = it.get("facts")
        if not isinstance(ids, list) or not ids or any(not isinstance(i, str) or i not in by_id for i in ids):
            why.append("bad_facts")
            continue
        values = [v for i in ids for v in by_id[i].values]
        texts: dict[str, str] = {}
        for lg in (["en", "ar"] if lang == "both" else [lang]):
            q = it.get(lg)
            if not isinstance(q, str):
                why.append("missing_language")
                break
            if pz is not None and "[P" in q:
                q = pz.restore(q, q) or q  # a placeholder left in is rejected by check_sentence
            if reason := check_question(q, lg, values):
                why.append(reason)
                break
            texts[lg] = q.strip()
        else:
            key = norm(texts.get("en") or texts.get("ar") or "")
            if key in seen:
                why.append("duplicate")
                continue
            seen.add(key)
            out.append(Suggestion(en=texts.get("en"), ar=texts.get("ar"), source="ai",
                                  about=sorted({by_id[i].values[0] for i in ids if by_id[i].kind != "reason"})))
    return out


def suggest(c: BriefContent, writer: Writer | None, rejected: list[str] | None = None) -> list[Suggestion]:
    """3 to 4 questions: the model's that pass the checks, topped up with code questions."""
    lang = c.language
    own = [x.original for x in c.patient_text if x.field.startswith("question_")]
    reason = next((x.original for x in c.patient_text if x.field == "reason"), None)
    pz = Pseudonymizer(known=[c.name] if c.name else []) if reason else None
    facts = facts_from(c, pz)
    out: list[Suggestion] = []
    sensitive = any(SENSITIVE.search(f.text) for f in facts)
    if writer is not None and not sensitive and any(f.kind != "reason" for f in facts):
        out = model_questions(writer(facts, lang, MAX_QUESTIONS, own), facts, lang, own, pz,
                              rejected)[:MAX_QUESTIONS]
    if len(out) < MIN_QUESTIONS:
        used = {a for s in out for a in s.about}
        out += code_questions(c, lang, MAX_QUESTIONS - len(out), used)
    return out[:MAX_QUESTIONS]
