"""The record as a numbered list of facts (F1, F2...). Built by code; the model may use only these, and every
sentence it writes names the facts it used, which become the citations.

Each fact carries the documents (and pages, when known) it came from. When a record has more facts than the
limit, the most useful ones are kept first: the page-text passages found for this question, allergies, conditions,
medicines, documents, test changes, the latest three results of each test and the latest three readings of each
vital, then the older results, newest first.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from assistant.schemas import (
    InAllergy,
    InCondition,
    InMedEntry,
    InMedication,
    InPage,
    InPoint,
    InReading,
    InRecord,
    InTest,
    InVital,
    Passage,
)


@dataclass
class Fact:
    id: str
    data: dict  # what the model sees (no None values)
    document_ids: list[str]
    pages: dict[str, int] = field(default_factory=dict)  # document_id -> first known page
    title: str | None = None  # page-text facts: the title the backend gave the document
    date: str | None = None  # page-text facts: the document's date, for a citation of a document not in the record

    def text(self) -> str:
        """Every value of the fact, for the checks on the answer."""
        out: list[str] = []
        for v in self.data.values():
            out.extend(v if isinstance(v, list) else [str(v)])
        return " ".join(out)


def _clean(d: dict) -> dict:
    return {k: v for k, v in d.items() if v not in (None, "", [])}


def _pages(refs: list[InPage]) -> dict[str, int]:
    out: dict[str, int] = {}
    for r in refs:
        if isinstance(r.page, int) and r.page >= 1 and r.document_id not in out:
            out[r.document_id] = r.page
    return out


Item = tuple[dict, list[str], dict[str, int]]  # (what the model sees, document ids, pages)


def _allergy(a: InAllergy) -> Item:
    return (_clean({"kind": "allergy", "substance": a.substance, "other_names": a.other_names,
                    "category": a.category, "criticality": a.criticality, "reactions": a.reactions,
                    "status": a.clinical_status, "verification": a.verification_status,
                    "recorded": a.recorded_at, "last_listed": a.last_seen}), a.document_ids, _pages(a.pages))


def _condition(c: InCondition) -> Item:
    return (_clean({"kind": "condition", "name": c.name, "other_names": c.other_names, "category": c.category,
                    "status": c.clinical_status, "verification": c.verification_status, "onset": c.onset,
                    "recorded": c.recorded_at, "last_listed": c.last_seen}), c.document_ids, _pages(c.pages))


def _medicine(m: InMedication, e: InMedEntry) -> Item:
    return (_clean({"kind": "medicine", "name": m.name, "other_names": m.other_names, "dosage": e.dosage,
                    "frequency": e.frequency, "route": e.route, "duration": e.duration,
                    "instructions": e.instructions, "first_listed": e.first_seen, "last_listed": e.last_seen}),
            e.document_ids, _pages(e.pages))


def _names(t: InTest) -> dict:
    return {"test": t.name, "other_names": t.other_names, "unit": t.unit}


def _change(t: InTest) -> Item | None:
    ch = t.change
    if not ch:
        return None
    points = [p for p in t.results if p.date in (ch.from_date, ch.to_date)]
    ids = [i for p in points for i in p.document_ids]
    return (_clean({"kind": "test_change", **_names(t), "from_date": ch.from_date, "from_value": ch.from_value,
                    "to_date": ch.to_date, "to_value": ch.to_value, "difference": ch.difference,
                    "percent": ch.percent, "days": ch.days}), list(dict.fromkeys(ids)),
            _pages([r for p in points for r in p.pages]))


def _result(t: InTest, p: InPoint) -> Item:
    return (_clean({"kind": "test_result", **_names(t), "value": p.value, "reference_range": p.reference_range,
                    "printed_flag": p.flag, "date": p.date}), p.document_ids, _pages(p.pages))


def _vital(v: InVital, r: InReading) -> Item:
    return (_clean({"kind": "vital", "name": v.name, "unit": v.unit, "value": r.value,
                    "measured_at": r.measured_at}), r.document_ids, {})


def _newest_first(points: list, date) -> list:
    """Dated items newest first, then the undated ones."""
    return [p for p in points if date(p)][::-1] + [p for p in points if not date(p)]


def _number(items: list[Item], extra: dict[int, tuple[str | None, str | None]] | None = None) -> list[Fact]:
    extra = extra or {}
    return [Fact(id=f"F{i + 1}", data=d, document_ids=list(ids), pages=pages, title=extra.get(i, (None,))[0],
                 date=extra.get(i, (None, None))[1]) for i, (d, ids, pages) in enumerate(items)]


def build_facts(record: InRecord, limit: int, passages: Sequence[Passage] = ()) -> tuple[list[Fact], bool]:
    """(facts, cut): cut is True when some facts were left out because of the limit. passages: already checked
    to belong to this patient and masked."""
    tiers: list[list[Item]] = [[] for _ in range(4)]
    extra: dict[int, tuple[str | None, str | None]] = {}
    for p in passages:
        extra[len(tiers[0])] = (p.title, p.date)
        tiers[0].append((_clean({"kind": "page_text", "title": p.title, "date": p.date, "page": p.page,
                                 "text": p.text}), [p.document_id], {p.document_id: p.page} if p.page else {}))
    tiers[0] += [_allergy(a) for a in record.allergies]
    tiers[0] += [_condition(c) for c in record.conditions]
    tiers[0] += [_medicine(m, e) for m in record.medications for e in m.history]
    for d in record.documents:
        tiers[0].append((_clean({"kind": "document", "document_id": d.document_id, "date": d.date,
                                 "document_type": d.document_type, "organization": d.organization}),
                         [d.document_id], {}))
    for t in record.tests:
        ch = _change(t)
        if ch:
            tiers[1].append(ch)
        for i, p in enumerate(_newest_first(t.results, lambda x: x.date)):
            tiers[1 if i < 3 else 3].append(_result(t, p))
    for v in record.vitals:
        for i, r in enumerate(_newest_first(v.readings, lambda x: x.measured_at)):
            tiers[2 if i < 3 else 3].append(_vital(v, r))
    flat = [f for tier in tiers for f in tier]
    return _number(flat[:limit], extra), len(flat) > limit


SUMMARY_LIMITS = {"allergy": 15, "condition": 15, "medicine": 15, "test": 15, "vital": 8}


def summary_facts(record: InRecord) -> tuple[list[Fact], bool]:
    """The facts of the record summary, chosen by code: every allergy and condition, the latest dose entry of each
    medicine, the latest result of each test (with its change between the two latest results), the latest reading
    of each vital. Within a kind the most recently dated come first; cut is True when a limit left some out. The
    model must mention every one of them."""
    def latest(items: list, date) -> list:  # newest first by date, stable, undated last
        return sorted(items, key=lambda x: date(x) or "", reverse=True)

    out: list[Item] = []
    cut = False

    def take(items: list[Item], kind: str) -> None:
        nonlocal cut
        cut = cut or len(items) > SUMMARY_LIMITS[kind]
        out.extend(items[:SUMMARY_LIMITS[kind]])

    take([_allergy(a) for a in latest(record.allergies, lambda a: a.last_seen or a.recorded_at)], "allergy")
    take([_condition(c) for c in latest(record.conditions, lambda c: c.last_seen or c.recorded_at)], "condition")
    meds = [(m, max(m.history, key=lambda e: (e.last_seen or "", e.first_seen or ""))) for m in record.medications
            if m.history]
    take([_medicine(m, e) for m, e in latest(meds, lambda me: me[1].last_seen)], "medicine")
    tests = [(t, _newest_first(t.results, lambda x: x.date)[0]) for t in record.tests if t.results]
    tests = latest(tests, lambda tp: tp[1].date)
    cut = cut or len(tests) > SUMMARY_LIMITS["test"]
    for t, p in tests[:SUMMARY_LIMITS["test"]]:
        out.append(_result(t, p))
        ch = _change(t)
        if ch:
            out.append(ch)
    vitals = [(v, _newest_first(v.readings, lambda x: x.measured_at)[0]) for v in record.vitals if v.readings]
    take([_vital(v, r) for v, r in latest(vitals, lambda vr: vr[1].measured_at)], "vital")
    return _number(out), cut
