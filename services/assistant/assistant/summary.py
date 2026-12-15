"""The whole record -> a short plain-language summary, in sections, every sentence cited.

Code picks the facts (facts.summary_facts: allergies, conditions, the latest entry of each medicine, the latest
result of each test and its change, the latest reading of each vital) and writes the overview sentence. The model
only words the facts, under the chat's checks (assistant/safety.py), plus two more: every chosen fact is
mentioned, and a sentence uses facts of one section only. Fail closed, but still useful: without AI consent, when
the model fails, or when one sentence fails a check, the whole summary is written by code from fixed templates
(wording.summary_sentence), never repaired.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from assistant import safety, wording
from assistant.chat import Citer, check_sentences, with_marks
from assistant.errors import ProviderFailed
from assistant.facts import Fact, summary_facts
from assistant.llm.base import Answerer, Ask
from assistant.schemas import (
    ModelInfo,
    RecordSummaryRequest,
    RecordSummaryResponse,
    SummarySection,
    SummarySentence,
)

SECTION_OF = {"allergy": "allergies", "condition": "conditions", "medicine": "medicines", "test_result": "tests",
              "test_change": "tests", "vital": "vitals"}
ORDER = ["overview", "allergies", "conditions", "medicines", "tests", "vitals"]
MAX_SUMMARY_CHARS = 8000
_ISO = re.compile(r"^(\d{4})-(\d{2})(?:-(\d{2}))?")


@dataclass
class Stats:
    n_facts: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reason: str | None = None


def day(iso: str | None, language: str) -> str | None:
    """2026-09-14 -> 14 September 2026 (or 14 سبتمبر 2026); 2026-09 -> September 2026; anything else unchanged."""
    if not iso:
        return None
    m = _ISO.match(iso)
    if not m or not 1 <= int(m.group(2)) <= 12:
        return iso
    month = wording.MONTHS[language][int(m.group(2)) - 1]
    return f"{int(m.group(3))} {month} {m.group(1)}" if m.group(3) else f"{month} {m.group(1)}"


def summarize(req: RecordSummaryRequest, answerer: Answerer, rid: str, *,
              consent_ok: bool) -> tuple[RecordSummaryResponse, Stats]:
    st = Stats()
    lang = req.language
    docs = req.record.documents

    def respond(kind: str, sections: list[SummarySection], cite: Citer | None, warnings: list[str],
                model: str | None = None) -> RecordSummaryResponse:
        if cite and cite.needs_review():
            warnings.append("source_needs_review")
        text = "\n\n".join(f"{s.title}\n" + " ".join(with_marks(x.text, x.citations) for x in s.sentences)
                           for s in sections)
        return RecordSummaryResponse(request_id=rid, language=lang, summary_type=kind, sections=sections,
                                     summary=text, citations=cite.citations if cite else [], warnings=warnings,
                                     medical_disclaimer=wording.SUMMARY_DISCLAIMER[lang],
                                     model=ModelInfo(provider=answerer.name if kind == "ai" else "code",
                                                     model=model if kind == "ai" else None))

    if not docs:
        empty = SummarySection(kind="overview", title=wording.SUMMARY_TITLES["overview"][lang],
                               sentences=[SummarySentence(text=wording.SUMMARY_EMPTY[lang], citations=[])])
        return respond("empty", [empty], None, []), st

    dates = sorted(d.date[:10] for d in docs if d.date)
    first, last = (day(dates[0], lang), day(dates[-1], lang)) if dates else (None, None)
    overview = SummarySentence(text=wording.overview(lang, len(docs), first, last), citations=[])
    facts, cut = summary_facts(req.record)
    st.n_facts = len(facts)
    warnings = ["summary_cut"] if cut else []
    by_id = {f.id: f for f in facts}

    def by_code(extra: list[str]) -> RecordSummaryResponse:
        cite = Citer(docs, by_id)
        rows = [(SECTION_OF[f.data["kind"]], wording.summary_sentence(f.data, lang, lambda d: day(d, lang)), [f.id])
                for f in facts]
        return respond("code", _sections(lang, overview, rows, cite), cite, [*warnings, *extra])

    if not facts:
        return by_code([]), st
    if not consent_ok:
        st.reason = "no_patient_consent"
        return by_code(["no_patient_consent"]), st
    try:
        res = answerer.answer(Ask(language=lang, question="", history=[], task="summary",
                                  facts=[{"id": f.id, **f.data} for f in facts]))
    except ProviderFailed as e:
        st.reason = e.reason
        return by_code(["ai_unavailable"]), st
    st.input_tokens, st.output_tokens = res.input_tokens, res.output_tokens
    sentences = res.answer.sentences if res.answer.answer_type == "from_record" else []
    reason = (check_sentences(sentences, by_id, lang, max_sentences=len(facts) + 6, max_chars=MAX_SUMMARY_CHARS)
              or _check_summary(sentences, facts))
    if reason:
        st.reason = reason
        return by_code(["summary_failed_checks"]), st
    cite = Citer(docs, by_id)
    rows = [(SECTION_OF[by_id[s.fact_ids[0]].data["kind"]], safety.strip_markers(s.text), s.fact_ids)
            for s in sentences]
    return respond("ai", _sections(lang, overview, rows, cite), cite, warnings, res.model), st


def _check_summary(sentences, facts: list[Fact]) -> str | None:
    """Every chosen fact mentioned; one section per sentence."""
    by_id = {f.id: f for f in facts}
    if {f.id for f in facts} - {fid for s in sentences for fid in s.fact_ids}:
        return "fact_left_out"
    for s in sentences:
        if len({SECTION_OF[by_id[fid].data["kind"]] for fid in s.fact_ids}) > 1:
            return "mixed_sections"
    return None


def _sections(lang: str, overview: SummarySentence, rows: list[tuple[str, str, list[str]]],
              cite: Citer) -> list[SummarySection]:
    """Sentences grouped by section in the fixed order, keeping their order within a section; citation numbers
    follow the order in which the reader meets them."""
    out = [SummarySection(kind="overview", title=wording.SUMMARY_TITLES["overview"][lang], sentences=[overview])]
    for kind in ORDER[1:]:
        mine = [SummarySentence(text=text, citations=cite.marks(ids)) for k, text, ids in rows if k == kind]
        if mine:
            out.append(SummarySection(kind=kind, title=wording.SUMMARY_TITLES[kind][lang], sentences=mine))
    return out
