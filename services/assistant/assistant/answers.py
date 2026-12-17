"""Answers written by code, for the questions assistant/intents.py recognises: small talk, admin requests, questions
that need a doctor, the record summary, imaging pictures and charts. No model writes these words (except the
record summary, which keeps its own checks and its code fallback), so they need no AI consent. Every value comes
from the record as printed and is cited like a model answer."""

from __future__ import annotations

import re

from assistant import intents, wording
from assistant.chat import Citer, with_marks
from assistant.chat import _fixed as fixed_response
from assistant.facts import _medicine, _number, _result, _vital
from assistant.llm.base import Answerer
from assistant.schemas import (
    Chart,
    ChartPoint,
    ChatRequest,
    ChatResponse,
    ModelInfo,
    RecordSummaryRequest,
)
from assistant.summary import day, summarize
from medrec.parsing import normalize_digits

MAX_POINTS = 24
_IMAGING = re.compile(r"radiolog|imaging|x-?ray|ultrasound|sonograph|mri|\bct\b|echo|mammo|scan|dexa|angiog")


def _respond(req: ChatRequest, rid: str, kind: str, text: str, cite: Citer | None, answerer: Answerer,
             warnings: list[str] | None = None, chart: Chart | None = None, provider: str = "code",
             model: str | None = None) -> ChatResponse:
    warnings = list(warnings or [])
    if cite and cite.needs_review():
        warnings.append("source_needs_review")
    return ChatResponse(request_id=rid, language=req.language, answer_type=kind, answer=text,
                        citations=cite.citations if cite else [], warnings=warnings,
                        medical_disclaimer=wording.DISCLAIMER[req.language],
                        model=ModelInfo(provider=provider, model=model), chart=chart)


def small_talk(req: ChatRequest, rid: str, kind: str, answerer: Answerer) -> ChatResponse:
    text = wording.SMALL_TALK[kind][req.language]
    if kind in ("greeting", "capabilities"):
        text += " " + wording.EXAMPLES[req.language]
    return _respond(req, rid, "chat", text, None, answerer)


def admin(req: ChatRequest, rid: str, answerer: Answerer) -> ChatResponse:
    return _respond(req, rid, "chat", wording.ADMIN[req.language], None, answerer)


def _latest(items: list, date) -> object | None:
    dated = [x for x in items if date(x)]
    return max(dated, key=date) if dated else (items[-1] if items else None)


def needs_doctor(req: ChatRequest, rid: str, answerer: Answerer) -> ChatResponse:
    """Who can answer, then what the documents say about the tests, medicines or vitals the question names (the
    latest of each, written by code from fixed templates and cited)."""
    lang, rec = req.language, req.record
    kind = intents.needs_doctor_kind(req.question)
    items = []
    for t in intents.tests_named(req.question, rec):
        p = _latest(t.results, lambda x: x.date)
        if p:
            items.append(_result(t, p))
    for m in intents.medicines_named(req.question, rec):
        e = _latest(m.history, lambda x: x.last_seen)
        if e:
            items.append(_medicine(m, e))
    for v in intents.vitals_named(req.question, rec):
        r = _latest(v.readings, lambda x: x.measured_at)
        if r:
            items.append(_vital(v, r))
    text = wording.NEEDS_DOCTOR[kind][lang]
    if not items:
        return _respond(req, rid, "needs_doctor", text, None, answerer)
    facts = _number(items[:6])
    cite = Citer(rec.documents, {f.id: f for f in facts})
    lines = [with_marks(wording.summary_sentence(f.data, lang, lambda d: day(d, lang)), cite.marks([f.id]))
             for f in facts]
    return _respond(req, rid, "needs_doctor", f"{text}\n{wording.WHAT_DOCUMENTS_SAY[lang]}\n" + "\n".join(lines),
                    cite, answerer)


def record_summary(req: ChatRequest, rid: str, answerer: Answerer, *, consent_ok: bool) -> ChatResponse:
    out, _ = summarize(RecordSummaryRequest(language=req.language, record=req.record), answerer, rid,
                       consent_ok=consent_ok)
    if out.summary_type == "empty":
        return _respond(req, rid, "not_in_record", wording.SUMMARY_EMPTY[req.language], None, answerer)
    return ChatResponse(request_id=rid, language=req.language, answer_type="from_record", answer=out.summary,
                        citations=out.citations, warnings=out.warnings,
                        medical_disclaimer=wording.DISCLAIMER[req.language], model=out.model)


def _doc_label(d, lang: str) -> str:
    kind = (d.document_type or "").replace("_", " ").strip()
    kind = {"radiology report": {"en": "Radiology report", "ar": "تقرير أشعة"}}.get(kind, {}).get(lang) or (
        kind.capitalize() if kind and kind != "other" else ("Report" if lang == "en" else "تقرير"))
    return f"{kind}, {d.organization}" if d.organization else kind


def imaging(req: ChatRequest, rid: str, answerer: Answerer, page_titles: dict[str, str]) -> ChatResponse:
    """The imaging reports in the record (by document type, or the title the backend gave the pages), cited."""
    lang = req.language
    docs = [d for d in req.record.documents
            if _IMAGING.search((d.document_type or "").lower()) or _IMAGING.search(page_titles.get(d.document_id, "")
                                                                                   .lower())]
    if not docs:
        return fixed_response(req, rid, "not_in_record", answerer, [])
    facts = _number([({"kind": "document", "document_id": d.document_id}, [d.document_id], {}) for d in docs])
    cite = Citer(req.record.documents, {f.id: f for f in facts})
    lines = []
    for d, f in zip(docs, facts, strict=True):
        label = page_titles.get(d.document_id) or _doc_label(d, lang)
        lines.append(with_marks(wording.imaging_line(label, day(d.date, lang), lang), cite.marks([f.id])))
    text = wording.IMAGING_LIST[lang] + "\n" + "\n".join(lines) + "\n" + wording.IMAGES_NOTE[lang]
    return _respond(req, rid, "from_record", text, cite, answerer)


def _number_of(value: str | None) -> float | None:
    v = normalize_digits(value or "").strip().replace(",", ".")
    return float(v) if re.fullmatch(r"-?\d+(?:\.\d+)?", v) else None


def chartable(req: ChatRequest) -> bool:
    rec = req.record
    return bool(intents.tests_named(req.question, rec) or intents.vitals_named(req.question, rec))


def chart(req: ChatRequest, rid: str, answerer: Answerer) -> ChatResponse:
    """One test (the one with the most results among those named) or one vital, every result oldest first, as a
    chart and as code-written lines. Nothing is judged; the printed flags are repeated as printed."""
    lang, rec = req.language, req.record
    tests = intents.tests_named(req.question, rec)
    vitals = intents.vitals_named(req.question, rec) if not tests else []
    if not tests and not vitals:
        names = [t.name for t in rec.tests if len(t.results) >= 2][:12]
        if not names:
            return fixed_response(req, rid, "not_in_record", answerer, [])
        sep = "، " if lang == "ar" else ", "
        return _respond(req, rid, "chat", wording.CHART_WHICH[lang].format(names=sep.join(names)), None, answerer)
    if tests:
        t = max(tests, key=lambda x: len(x.results))
        pts = sorted([p for p in t.results if p.date], key=lambda p: p.date)[-MAX_POINTS:]
        pts += [p for p in t.results if not p.date][:2]
        facts = _number([_result(t, p) for p in pts])
        name, unit, kind = t.name, t.unit, "test"
        rng = next((p.reference_range for p in reversed(pts) if p.reference_range), None)
        raw = [(p.value or "", p.date, p.flag) for p in pts]
    else:
        v = vitals[0]
        rs = sorted([r for r in v.readings if r.measured_at], key=lambda r: r.measured_at)[-MAX_POINTS:]
        facts = _number([_vital(v, r) for r in rs])
        name, unit, kind, rng = v.name, v.unit, "vital", None
        raw = [(r.value or "", r.measured_at, None) for r in rs]
    cite = Citer(rec.documents, {f.id: f for f in facts})
    points, lines = [], []
    for (value, when, flag), f in zip(raw, facts, strict=True):
        marks = cite.marks([f.id])
        shown = f"{value} {unit}".strip() if unit else value
        points.append(ChartPoint(date=(when or "")[:10] or None, value=value, number=_number_of(value), flag=flag,
                                 citations=marks))
        lines.append(with_marks(wording.chart_point(shown, day((when or "")[:10] or None, lang), flag, lang), marks))
    dates = [p.date for p in points if p.date]
    intro = wording.chart_intro(name, len(points), day(dates[0], lang) if dates else None,
                                day(dates[-1], lang) if dates else None, lang)
    text = intro + "\n" + "\n".join(lines)
    if len(points) == 1:
        text += "\n" + wording.CHART_ONE[lang]
    return _respond(req, rid, "from_record", text, cite, answerer,
                    chart=Chart(kind=kind, name=name, unit=unit, reference_range=rng, points=points))


def explicit_graph(question: str) -> bool:
    return bool(re.search(r"\b(?:graph|chart|plot)\b|رسم|منحنى|مخطط|جراف", question.casefold()))
