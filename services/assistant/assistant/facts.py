"""The record as a numbered list of facts (F1, F2...). Built by code; the model may use only these, and every
sentence it writes names the facts it used, which become the citations.

Each fact carries the documents (and pages, when known) it came from. When a record has more facts than the
limit, the most useful ones are kept first: allergies, conditions, medicines, documents, test changes, the latest
three results of each test and the latest three readings of each vital, then the older results, newest first.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from assistant.schemas import InPage, InRecord


@dataclass
class Fact:
    id: str
    data: dict  # what the model sees (no None values)
    document_ids: list[str]
    pages: dict[str, int] = field(default_factory=dict)  # document_id -> first known page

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


def build_facts(record: InRecord, limit: int) -> tuple[list[Fact], bool]:
    """(facts, cut): cut is True when some facts were left out because of the limit."""
    tiers: list[list[tuple[dict, list[str], dict[str, int]]]] = [[] for _ in range(4)]
    for a in record.allergies:
        tiers[0].append((_clean({"kind": "allergy", "substance": a.substance, "other_names": a.other_names,
                                 "category": a.category, "criticality": a.criticality, "reactions": a.reactions,
                                 "status": a.clinical_status, "verification": a.verification_status,
                                 "recorded": a.recorded_at, "last_listed": a.last_seen}),
                         a.document_ids, _pages(a.pages)))
    for c in record.conditions:
        tiers[0].append((_clean({"kind": "condition", "name": c.name, "other_names": c.other_names,
                                 "category": c.category, "status": c.clinical_status,
                                 "verification": c.verification_status, "onset": c.onset, "recorded": c.recorded_at,
                                 "last_listed": c.last_seen}), c.document_ids, _pages(c.pages)))
    for m in record.medications:
        for e in m.history:
            tiers[0].append((_clean({"kind": "medicine", "name": m.name, "other_names": m.other_names,
                                     "dosage": e.dosage, "frequency": e.frequency, "route": e.route,
                                     "duration": e.duration, "instructions": e.instructions,
                                     "first_listed": e.first_seen, "last_listed": e.last_seen}),
                             e.document_ids, _pages(e.pages)))
    for d in record.documents:
        tiers[0].append((_clean({"kind": "document", "document_id": d.document_id, "date": d.date,
                                 "document_type": d.document_type, "organization": d.organization}),
                         [d.document_id], {}))
    for t in record.tests:
        names = {"test": t.name, "other_names": t.other_names, "unit": t.unit}
        if t.change:
            ch = t.change
            ids = [i for p in t.results if p.date in (ch.from_date, ch.to_date) for i in p.document_ids]
            tiers[1].append((_clean({"kind": "test_change", **names, "from_date": ch.from_date,
                                     "from_value": ch.from_value, "to_date": ch.to_date, "to_value": ch.to_value,
                                     "difference": ch.difference, "percent": ch.percent, "days": ch.days}),
                             list(dict.fromkeys(ids)), {}))
        # newest first; undated results last
        dated = [p for p in t.results if p.date][::-1] + [p for p in t.results if not p.date]
        for i, p in enumerate(dated):
            fact = (_clean({"kind": "test_result", **names, "value": p.value, "reference_range": p.reference_range,
                            "printed_flag": p.flag, "date": p.date}), p.document_ids, _pages(p.pages))
            tiers[1 if i < 3 else 3].append(fact)
    for v in record.vitals:
        rs = [r for r in v.readings if r.measured_at][::-1] + [r for r in v.readings if not r.measured_at]
        for i, r in enumerate(rs):
            fact = (_clean({"kind": "vital", "name": v.name, "unit": v.unit, "value": r.value,
                            "measured_at": r.measured_at}), r.document_ids, {})
            tiers[2 if i < 3 else 3].append(fact)
    flat = [f for tier in tiers for f in tier]
    kept = flat[:limit]
    facts = [Fact(id=f"F{i + 1}", data=d, document_ids=list(ids), pages=pages)
             for i, (d, ids, pages) in enumerate(kept)]
    return facts, len(flat) > limit
