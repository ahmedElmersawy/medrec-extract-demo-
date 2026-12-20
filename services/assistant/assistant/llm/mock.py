"""Offline answerer for tests and local runs: no network. It finds facts whose name is written in the question
(or a few topic words such as "allergy"), else the page text sharing most words with the question, and answers
with fixed templates. Not a measure of answer quality: it exercises the pipeline, the checks and the citations."""

from __future__ import annotations

import re

from assistant.llm.base import Answer, Answerer, AnswerResult, Ask, ResultRef, Sentence
from assistant.safety import norm
from assistant.wording import summary_sentence

_WORD = re.compile(r"\w{4,}")
_STOP = {"what", "does", "did", "said", "says", "about", "from", "with", "that", "this", "which", "when", "where",
         "there", "have", "were", "document", "report", "ماذا", "التقرير", "تقرير", "يقول", "قال"}

_TOPICS = {
    "allergy": ("allerg", "حساسي"),
    "medicine": ("medicine", "medication", "drug", "prescri", "دواء", "ادويه", "الادويه", "علاج"),
    "condition": ("condition", "problem list", "illness", "مرض", "امراض", "حالات"),
}
_CHANGE = ("change", "changed", "trend", "compare", "over time", "تغير", "تغيرت", "مقارنه")


def _names(f: dict) -> list[str]:
    main = f.get("test") or f.get("name") or f.get("substance")
    return [n for n in [main, *f.get("other_names", [])] if n]


def _join(*parts: str | None) -> str:
    return " ".join(p for p in parts if p)


def _sentence(f: dict, lang: str) -> str:
    k = f["kind"]
    ar = lang == "ar"
    if k == "test_result":
        s = (f"كانت نتيجة {f['test']} {_join(f.get('value'), f.get('unit'))} بتاريخ {f.get('date')}." if ar else
             f"Your {f['test']} result was {_join(f.get('value'), f.get('unit'))} on {f.get('date')}.")
        if f.get("printed_flag"):
            s += (f" وطبع التقرير العلامة {f['printed_flag']}." if ar else
                  f" The report printed the flag {f['printed_flag']}.")
        return s
    if k == "test_change":
        return (f"كانت نتيجة {f['test']} {f['from_value']} بتاريخ {f['from_date']}، ثم {f['to_value']} بتاريخ "
                f"{f['to_date']}." if ar else
                f"Your {f['test']} was {f['from_value']} on {f['from_date']} and {f['to_value']} on {f['to_date']}.")
    if k == "medicine":
        how = _join(f.get("dosage"), f.get("frequency"))
        when = (f.get("first_listed"), f.get("last_listed"))
        if ar:
            return f"الدواء {f['name']} مذكور {('بجرعة ' + how) if how else ''} في مستنداتك بتاريخ {when[1]}."
        return f"{f['name']} is listed{(' with ' + how) if how else ''} in your document of {when[1]}."
    if k == "allergy":
        return (f"تذكر مستنداتك حساسية من {f['substance']}." if ar else
                f"Your documents list an allergy to {f['substance']}.")
    if k == "condition":
        return f"تذكر مستنداتك الحالة {f['name']}." if ar else f"Your documents list {f['name']}."
    if k == "vital":
        return (f"كانت قراءة {f['name']} {_join(f.get('value'), f.get('unit'))} بتاريخ {f.get('measured_at')}."
                if ar else f"Your {f['name']} was {_join(f.get('value'), f.get('unit'))} on {f.get('measured_at')}.")
    return ""


class MockAnswerer(Answerer):
    name = "mock"
    model = "mock"

    def answer(self, ask: Ask) -> AnswerResult:
        if ask.task == "summary":  # one fixed-template sentence per fact, like the summary written by code
            from assistant.summary import day

            sentences = [Sentence(text=summary_sentence(f, ask.language, lambda d: day(d, ask.language)),
                                  fact_ids=[f["id"]]) for f in ask.facts]
            return AnswerResult(Answer(answer_type="from_record", sentences=sentences), self.model)
        q = norm(ask.question)
        wants_change = any(w in q for w in _CHANGE)
        chosen: list[dict] = []
        seen_names: set[tuple[str, str]] = set()
        for f in ask.facts:
            names = _names(f)
            if not names or not any(norm(n) in q for n in names):
                continue
            key = (f["kind"].replace("test_change", "test").replace("test_result", "test"), norm(names[0]))
            if f["kind"] == "test_change" and not wants_change:
                continue
            if key in seen_names:  # facts are newest first: keep the latest result / entry only
                continue
            seen_names.add(key)
            chosen.append(f)
        if not chosen:
            for kind, words in _TOPICS.items():
                if any(w in q for w in words):
                    chosen += [f for f in ask.facts if f["kind"] == kind][:6]
        if not chosen:
            page = _page_answer(ask, q)
            if page:
                return AnswerResult(Answer(answer_type="from_record", sentences=[page]), self.model)
            return AnswerResult(Answer(answer_type="not_in_record", sentences=[]), self.model)
        sentences = [Sentence(text=_sentence(f, ask.language), fact_ids=[f["id"]]) for f in chosen[:6]]
        results = [ResultRef(fact_id=f["id"], test=f["test"], value=f.get("value", ""), unit=f.get("unit"))
                   for f in chosen[:6] if f["kind"] == "test_result"]
        return AnswerResult(Answer(answer_type="from_record", sentences=sentences, results=results), self.model)


def _page_answer(ask: Ask, q: str) -> Sentence | None:
    """The sentence of a page_text sharing most words with the question, quoted."""
    qw = set(_WORD.findall(q)) - _STOP
    best: tuple[int, str, dict] | None = None
    for f in ask.facts:
        if f["kind"] != "page_text":
            continue
        for sent in re.split(r"(?<=[.!?؟])\s+|\n", f["text"]):
            hits = len(qw & set(_WORD.findall(norm(sent))))
            if hits and (best is None or hits > best[0]):
                best = (hits, sent.strip(), f)
    if not best:
        return None
    _, sent, f = best
    when = f.get("date") or ""
    text = (f"يقول مستندك {when}: {sent}" if ask.language == "ar" else f"Your document {when} says: {sent}")
    return Sentence(text=re.sub(r"\s+", " ", text), fact_ids=[f["id"]])
