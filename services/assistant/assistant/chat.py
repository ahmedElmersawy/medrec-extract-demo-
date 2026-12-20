"""One question -> one checked, cited answer.

Order (each step can end the answer with a fixed sentence written by code):
1. danger words -> urgent-care message (no model, no consent needed);
2. a question about someone else (my son's, my wife's...) -> only your own record (no model);
   small talk, admin requests, questions that need a doctor, the record summary, imaging pictures and charts ->
   answered by code (assistant/intents.py decides, assistant/answers.py writes; no model, except the summary);
3. an empty record -> not in your documents;
4. no consent for AI (or abroad) -> unavailable, nothing sent;
   page-text passages of another patient (or sent without a user_id) are dropped first, and the rest masked;
5. the model answers from the numbered facts (question and history masked first);
6. every sentence is checked (assistant/safety.py); one failure -> unavailable, except a number that does not
   match its document, which becomes the document's value or a "could not confirm" note (assistant/results.py,
   logged as value_mismatch);
7. code adds the citation numbers after each sentence and the disclaimer; test results become rows drawn from
   the documents (`blocks`).
"""

from __future__ import annotations

from dataclasses import dataclass

from assistant import results, safety, wording
from assistant.errors import ProviderFailed
from assistant.facts import Fact, build_facts
from assistant.llm.base import Answerer, Ask
from assistant.logs import event
from assistant.schemas import ChatRequest, ChatResponse, Citation, InDocument, ModelInfo
from medrec.deid import mask_text
from medrec.region import DEFAULT_REGION

MAX_ANSWER_CHARS = 1500


@dataclass
class Stats:
    n_facts: int = 0
    n_masked: int = 0
    n_passages: int = 0
    n_passages_dropped: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    reason: str | None = None
    n_mismatches: int = 0


def _fixed(req: ChatRequest, rid: str, kind: str, answerer: Answerer, warnings: list[str],
           model: str | None = None, *, region: str = DEFAULT_REGION) -> ChatResponse:
    if kind == "urgent":
        text = wording.urgent(region, req.language, self_harm=safety.self_harm(req.question))
    else:
        texts = {"needs_doctor": wording.REFUSED, "not_in_record": wording.NOT_IN_RECORD,
                 "unavailable": wording.UNAVAILABLE}[kind]
        if "other_person" in warnings:
            texts = wording.OTHER_PERSON
        text = texts[req.language]
    return ChatResponse(request_id=rid, language=req.language, answer_type=kind, answer=text, citations=[],
                        warnings=warnings, medical_disclaimer=wording.DISCLAIMER[req.language],
                        model=ModelInfo(provider=answerer.name, model=model))


def chat(req: ChatRequest, answerer: Answerer, rid: str, *, max_facts: int, consent_ok: bool,
         region: str = DEFAULT_REGION) -> tuple[ChatResponse, Stats]:
    from assistant import answers, intents  # answers uses the summary, which uses this module

    st = Stats()
    q = req.question
    if safety.urgent(q):
        return _fixed(req, rid, "urgent", answerer, [], region=region), st
    if safety.about_someone_else(q):
        return _fixed(req, rid, "not_in_record", answerer, ["other_person"]), st
    talk = intents.small_talk(q)
    if talk:
        return answers.small_talk(req, rid, talk, answerer), st
    if intents.admin(q):
        return answers.admin(req, rid, answerer), st
    if safety.asks_for_advice(q) or intents.needs_doctor(q):
        return answers.needs_doctor(req, rid, answerer), st
    if intents.images(q):
        titles = {p.document_id: p.title for p in req.passages if p.title and p.user_id == req.user_id}
        return answers.imaging(req, rid, answerer, titles), st
    if intents.chart(q) or intents.summary(q):
        if answers.chartable(req) or answers.explicit_graph(q):
            return answers.chart(req, rid, answerer), st
        if intents.summary(q):
            return answers.record_summary(req, rid, answerer, consent_ok=consent_ok), st
    # A passage of another patient is never used, whatever the backend sent (spec: chat-side isolation check).
    mine = [p for p in req.passages if req.user_id is not None and p.user_id == req.user_id]
    st.n_passages_dropped = len(req.passages) - len(mine)
    passages = []
    for p in mine:
        masked, k = mask_text(p.text)
        st.n_masked += k
        passages.append(p.model_copy(update={"text": masked}))
    st.n_passages = len(passages)
    facts, cut = build_facts(req.record, max_facts, passages)
    st.n_facts = len(facts)
    warnings = ["record_cut"] if cut else []
    if st.n_passages_dropped:
        warnings.append("passage_dropped")
    if not facts:
        return _fixed(req, rid, "not_in_record", answerer, warnings), st
    if not consent_ok:
        st.reason = "no_patient_consent"
        return _fixed(req, rid, "unavailable", answerer, [*warnings, "no_patient_consent"]), st

    question, n = mask_text(req.question)
    history = []
    for t in req.history:
        masked, k = mask_text(t.text)
        history.append({"role": t.role, "text": masked})
        n += k
    st.n_masked += n
    by_id = {f.id: f for f in facts}
    try:
        res = answerer.answer(Ask(language=req.language, question=question, history=history,
                                  facts=[{"id": f.id, **f.data} for f in facts]))
    except ProviderFailed as e:
        st.reason = e.reason
        return _fixed(req, rid, "unavailable", answerer, [*warnings, "ai_unavailable"]), st
    st.input_tokens, st.output_tokens = res.input_tokens, res.output_tokens
    ans = res.answer
    if ans.answer_type == "refused":  # the model saw a question for a doctor that the code did not catch
        return answers.needs_doctor(req, rid, answerer), st
    if ans.answer_type != "from_record":
        return _fixed(req, rid, ans.answer_type, answerer, warnings, res.model, region=region), st

    cite = Citer(req.record.documents, by_id)
    laid = results.lay_out(ans, by_id, cite, req.language, max_chars=MAX_ANSWER_CHARS)
    st.n_mismatches = len(laid.mismatches)
    for why, kind in laid.mismatches:  # the reason and the kind of fact only: never a value or a name
        event("value_mismatch", request_id=rid, reason=why, fact_kind=kind)
    if laid.reason:
        st.reason = laid.reason
        return _fixed(req, rid, "unavailable", answerer, [*warnings, "answer_failed_checks"], res.model), st
    if laid.mismatches:
        warnings.append("value_corrected")
    if cite.needs_review():
        warnings.append("source_needs_review")
    return ChatResponse(request_id=rid, language=req.language, answer_type="from_record", answer=laid.answer,
                        citations=cite.citations, warnings=warnings, medical_disclaimer=wording.DISCLAIMER[req.language],
                        model=ModelInfo(provider=answerer.name, model=res.model), blocks=laid.blocks), st


def check_sentences(sentences, by_id: dict[str, Fact], language: str, *, max_sentences: int = safety.MAX_SENTENCES,
           max_chars: int = MAX_ANSWER_CHARS) -> str | None:
    if not sentences:
        return "no_sentences"
    if len(sentences) > max_sentences:
        return "too_many_sentences"
    if sum(len(s.text) for s in sentences) > max_chars:
        return "too_long"
    all_texts: list[str] = []
    for s in sentences:
        if not s.fact_ids or any(fid not in by_id for fid in s.fact_ids):
            return "unknown_or_missing_fact"
        cited = [by_id[fid] for fid in s.fact_ids]
        if not any(f.document_ids for f in cited):
            return "fact_without_document"
        texts = [f.text() for f in cited]
        reason = safety.check_sentence(safety.strip_markers(s.text), texts)
        if reason:
            return reason
        all_texts += texts
    return safety.check_language(" ".join(safety.strip_markers(s.text) for s in sentences), language, all_texts)


class Citer:
    """Numbers the sources in the order the sentences first use them: one citation per (document, page)."""

    def __init__(self, documents: list[InDocument], by_id: dict[str, Fact]) -> None:
        self.docs = {d.document_id: d for d in documents}
        self.by_id = by_id
        self.citations: list[Citation] = []
        self._index: dict[tuple[str, int | None], int] = {}

    def marks(self, fact_ids: list[str]) -> list[int]:
        out: list[int] = []
        for fid in dict.fromkeys(fact_ids):
            f = self.by_id[fid]
            for doc_id in f.document_ids:
                key = (doc_id, f.pages.get(doc_id))
                if key[1] is None:  # no page known: the document's first citation will do
                    key = next((k for k in self._index if k[0] == doc_id), key)
                if key not in self._index:
                    self._index[key] = len(self.citations) + 1
                    self.citations.append(_citation(self._index[key], doc_id, key[1], self.docs.get(doc_id), f))
                if self._index[key] not in out:
                    out.append(self._index[key])
        return out

    def needs_review(self) -> bool:
        return any(c.document_id in self.docs and self.docs[c.document_id].needs_review for c in self.citations)


def with_marks(text: str, marks: list[int]) -> str:
    return text + "".join(f" [{m}]" for m in marks)


def _citation(n: int, doc_id: str, page: int | None, d: InDocument | None, f: Fact) -> Citation:
    return Citation(n=n, document_id=doc_id, document_type=d.document_type if d else None,
                    organization=d.organization if d else None, date=d.date if d and d.date else f.date, page=page,
                    title=f.title)
