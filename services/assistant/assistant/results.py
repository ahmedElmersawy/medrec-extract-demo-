"""Test results in a model answer become rows drawn from the documents, never from the model's text.

The model lists the test_result facts it mentions (fact id, test, value, unit). Code looks each one up and
compares the model's value, unit and test name with the fact, which is the document's extraction:
- equal: the row is shown (checked "matched");
- different: the row still shows the document's value with its source (checked "corrected"), and the
  mismatch is logged.
A sentence that only states test results is shown as those rows. If such a sentence writes a number that is
not in the facts it cites, the sentence is dropped, and the rows show the document's values ("corrected").
Any other sentence with such a number (a medicine dose, a vital) is replaced by a fixed "could not confirm"
note that links to its documents. Every other failed check still rejects the whole answer (fail closed).
Logs carry the reason and the kind of fact only: never a value, a name or any text.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from assistant import safety, wording
from assistant.facts import Fact
from assistant.llm.base import Answer
from assistant.schemas import AnswerBlock, ResultRow

_NUMBERS = re.compile(r"[0-9\u0660-\u0669\u06f0-\u06f9]+(?:[.,][0-9\u0660-\u0669\u06f0-\u06f9]+)*")
MISMATCH_REASONS = ("unknown_fact", "not_a_result", "value_differs", "unit_differs", "test_differs",
                    "sentence_number")


@dataclass
class Laid:
    blocks: list[AnswerBlock] = field(default_factory=list)
    answer: str = ""
    mismatches: list[tuple[str, str]] = field(default_factory=list)  # (reason, fact kind)
    reason: str | None = None  # set when the whole answer is rejected
    n_results: int = 0


def _names(f: Fact) -> list[str]:
    return [n for n in [f.data.get("test"), *f.data.get("other_names", [])] if n]


def compare(ref, f: Fact | None) -> str | None:
    """The mismatch between one listed result and its fact, or None."""
    if f is None:
        return "unknown_fact"
    if f.data.get("kind") != "test_result":
        return "not_a_result"
    if safety.numbers(ref.value) != safety.numbers(str(f.data.get("value", ""))) or not ref.value.strip():
        return "value_differs"
    if (ref.unit or "").strip() and safety.norm(ref.unit or "") != safety.norm(str(f.data.get("unit", ""))):
        return "unit_differs"
    if safety.norm(ref.test) not in {safety.norm(n) for n in _names(f)}:
        return "test_differs"
    return None


def lay_out(ans: Answer, by_id: dict[str, Fact], cite, language: str, *,
            max_sentences: int = safety.MAX_SENTENCES, max_chars: int = 1500) -> Laid:
    from assistant.summary import day  # summary imports chat, which imports this module

    out = Laid()
    sentences = ans.sentences
    if not sentences:
        out.reason = "no_sentences"
        return out
    if len(sentences) > max_sentences:
        out.reason = "too_many_sentences"
        return out
    if sum(len(s.text) for s in sentences) > max_chars:
        out.reason = "too_long"
        return out

    listed: dict[str, str] = {}  # fact id -> "matched" | "corrected"
    for ref in ans.results:
        f = by_id.get(ref.fact_id)
        why = compare(ref, f)
        if why in ("unknown_fact", "not_a_result"):
            out.mismatches.append((why, f.data.get("kind", "none") if f else "none"))
            continue
        if why:
            out.mismatches.append((why, "test_result"))
        listed[ref.fact_id] = "corrected" if why or listed.get(ref.fact_id) == "corrected" else "matched"

    shown: set[str] = set()
    rows: list[ResultRow] = []
    text_parts: list[str] = []
    kept_texts: list[str] = []
    kept_facts: list[str] = []
    plain: list[str] = []

    def row(fid: str, checked: str) -> None:
        if fid in shown:
            return
        f = by_id[fid]
        value = str(f.data.get("value", "")).strip()
        if not value or not f.document_ids:
            return
        shown.add(fid)
        n = cite.marks([fid])[0]
        c = cite.citations[n - 1]
        rows.append(ResultRow(test=str(f.data.get("test")), value=value, unit=f.data.get("unit"),
                              reference_range=f.data.get("reference_range"), printed_flag=f.data.get("printed_flag"),
                              date=f.data.get("date"), document_id=c.document_id, page=c.page, citation=n,
                              checked=checked))  # type: ignore[arg-type]

    def flush_text() -> None:
        if text_parts:
            out.blocks.append(AnswerBlock(kind="text", text=" ".join(text_parts)))
            plain.append(" ".join(text_parts))
            text_parts.clear()

    def flush_rows() -> None:
        if rows:
            out.blocks.append(AnswerBlock(kind="results", results=list(rows)))
            plain.extend(wording.result_line(r.test, r.value, r.unit, day(r.date, language), r.printed_flag,
                                             language) + f" [{r.citation}]" for r in rows)
            out.n_results += len(rows)
            rows.clear()

    for s in sentences:
        if not s.fact_ids or any(fid not in by_id for fid in s.fact_ids):
            out.reason = "unknown_or_missing_fact"
            return out
        cited = [by_id[fid] for fid in s.fact_ids]
        if not any(f.document_ids for f in cited):
            out.reason = "fact_without_document"
            return out
        text = safety.strip_markers(s.text)
        texts = [f.text() for f in cited]
        why = safety.check_sentence(text, texts)
        if why == "number_not_in_facts":  # the other checks still apply (advice, judgement words...)
            other = safety.check_sentence(_NUMBERS.sub("", text), texts)
            if other:
                out.reason = other
                return out
        # A sentence citing only results that writes a number states those results: it is shown as their rows.
        # One without a number ("Here are your latest results.") stays as text.
        all_results = all(f.data.get("kind") == "test_result" for f in cited) and bool(safety.numbers(text))
        if why and why != "number_not_in_facts":
            out.reason = why
            return out
        if all_results:  # shown as rows, from the documents
            flush_text()
            for fid in dict.fromkeys(s.fact_ids):
                if why:
                    out.mismatches.append(("sentence_number", "test_result"))
                row(fid, "corrected" if why else listed.get(fid, "not_listed"))
            continue
        flush_rows()
        if why:  # a number that is not in the cited facts, in a sentence that is not only results
            flush_text()
            out.mismatches.extend(("sentence_number", str(f.data.get("kind"))) for f in cited)
            marks = cite.marks(s.fact_ids)
            out.blocks.append(AnswerBlock(kind="unconfirmed", text=wording.UNCONFIRMED[language], citations=marks))
            plain.append(wording.UNCONFIRMED[language] + "".join(f" [{m}]" for m in marks))
            continue
        text_parts.append(text + "".join(f" [{m}]" for m in cite.marks(s.fact_ids)))
        kept_texts += texts
        kept_facts.append(text)
    # Results the model listed but no sentence stated: shown after the rest.
    for fid, checked in listed.items():
        if fid not in shown:
            flush_text()
            row(fid, checked)
    flush_text()
    flush_rows()
    if kept_facts:
        why = safety.check_language(" ".join(kept_facts), language, kept_texts)
        if why:
            out.reason = why
            return out
    if not out.blocks:
        out.reason = "no_sentences"
        return out
    out.answer = " ".join(plain) if len(out.blocks) == 1 and out.blocks[0].kind == "text" else "\n".join(plain)
    return out
