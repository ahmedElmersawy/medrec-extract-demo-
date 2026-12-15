"""Layer 0 documents -> one patient record. Pure code, no model, no I/O. Rules: docs/DESIGN_layer1_record.md."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal

from medrec.catalog import default_catalog, normalize_name, normalize_unit
from medrec.parsing import normalize_digits, parse_value
from record.errors import ServiceError
from record.schemas import (
    AllergyEntry,
    BuildRecordRequest,
    Change,
    ConditionEntry,
    InDocument,
    MedicationEntry,
    MedicationSeries,
    PageRef,
    RecordResponse,
    ResultPoint,
    TestSeries,
    TimelineDocument,
    VitalReading,
    VitalSeries,
)

ISO_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PLACEHOLDERS = {"", "-", "--", "—", "–", "n/a", "na", "null", "none", "nil", "."}
FORM_WORDS = {"tablet", "tablets", "tab", "tabs", "capsule", "capsules", "cap", "caps", "قرص", "اقراص", "أقراص",
              "حبوب", "حبه", "كبسول", "كبسوله", "كبسولات"}


def _present(v: str | None) -> bool:
    return v is not None and v.strip().casefold() not in PLACEHOLDERS


def _iso_date(s: str | None) -> str | None:
    """A valid ISO date or None (never guess)."""
    if not s or not ISO_DATE.match(s.strip()):
        return None
    try:
        date.fromisoformat(s.strip())
    except ValueError:
        return None
    return s.strip()


def _when_key(s: str | None) -> tuple[int, str]:
    """Sort key for a date or date-time string as written (Apple '2026-03-01 08:00:00 +0300', FHIR ISO)."""
    if not s:
        return (1, "")
    t = re.sub(r"\s([+-]\d{2}):?(\d{2})$", r"\1:\2", s.strip()).replace(" ", "T", 1)
    try:
        return (0, datetime.fromisoformat(t).isoformat())
    except ValueError:
        return (0, s.strip()[:10]) if _iso_date(s.strip()[:10]) else (1, s)


def _value_key(v: str | None) -> str:
    return normalize_digits(v or "").replace(" ", "").casefold()


def _unit_label(units: Counter[str]) -> str | None:
    return units.most_common(1)[0][0] if units else None


def _decimal(v: str) -> tuple[Decimal, int] | None:
    """(number, decimal places as printed) for a plain number; None for '<0.5', text, or unreadable values.
    Uses the shared parser, so Arabic-Indic digits and the Arabic decimal sign work."""
    p = parse_value(v)
    if p.numeric is None or p.qualifier is not None or p.error:
        return None
    d = Decimal(repr(p.numeric))
    if d == d.to_integral_value():
        d = d.quantize(Decimal(1))
    printed = re.search(r"([.,])(\d+)\s*$", normalize_digits(v).strip())
    if printed and (printed.group(1) == "." or d != d.to_integral_value()):
        places = len(printed.group(2))  # "13.50" -> 2; "13,5" -> 1; but "1,200" (thousands) -> 0
    else:
        places = 0
    return d, places


def _fmt(d: Decimal, places: int) -> str:
    q = Decimal(1).scaleb(-places) if places > 0 else Decimal(1)
    out = format(d.quantize(q), "f")
    return "0" if out in ("-0", "-0.0") else out


def _change(points: list[ResultPoint]) -> Change | None:
    dated = [p for p in points if p.date and p.value is not None]
    nums = [(p, _decimal(p.value)) for p in dated]  # type: ignore[arg-type]
    nums2 = [(p, n) for p, n in nums if n is not None]
    if len(nums2) < 2:
        return None
    (a, (x, px)), (b, (y, py)) = nums2[-2], nums2[-1]
    if a.date == b.date:
        return None  # same day: a conflict, not a change
    places = max(px, py)
    diff = y - x
    percent = None if x == 0 else _fmt(diff / x * 100, 1)
    return Change(from_date=a.date, to_date=b.date, from_value=a.value, to_value=b.value,  # type: ignore[arg-type]
                  difference=("+" if diff > 0 else "") + _fmt(diff, places),
                  percent=None if percent is None else ("+" if diff > 0 else "") + percent,
                  days=(date.fromisoformat(b.date) - date.fromisoformat(a.date)).days)  # type: ignore[arg-type]


def medication_key(name: str) -> str:
    """Normalized name, strength kept ('500 mg' == '500mg'), dosage-form words ignored."""
    n = normalize_name(normalize_digits(name))
    n = re.sub(r"(\d)\s+([a-zμµ%])", r"\1\2", n)
    return " ".join(w for w in n.split() if w not in FORM_WORDS)


@dataclass
class _Test:
    identity: str
    catalog_id: str | None
    display: str | None
    names: Counter[str] = field(default_factory=Counter)
    units: Counter[str] = field(default_factory=Counter)
    points: dict[tuple[str | None, str], ResultPoint] = field(default_factory=dict)  # (date, value key) -> point
    latest_name: tuple[tuple[int, str], str] | None = None


def _signature(doc: InDocument) -> tuple:
    e = doc.extraction
    return (e.report_date, e.document_type,
            tuple(sorted((normalize_name(x.test_name or ""), _value_key(x.value), normalize_unit(x.unit or ""))
                         for x in e.labs)),
            tuple(sorted((medication_key(m.name or ""), m.dosage or "", m.frequency or "") for m in e.medications)),
            tuple(sorted((v.name or "", v.value or "", v.measured_at or "") for v in e.vitals)),
            tuple(sorted((normalize_name(a.substance or ""), a.clinical_status or "") for a in e.allergies)),
            tuple(sorted((normalize_name(c.name or ""), c.clinical_status or "") for c in e.conditions)))


def _add_page(refs: list[PageRef], document_id: str, page: int | None) -> None:
    if isinstance(page, int) and page >= 1 and not any(p.document_id == document_id and p.page == page
                                                         for p in refs):
        refs.append(PageRef(document_id=document_id, page=page))


def _items(e) -> int:
    return len(e.labs) + len(e.medications) + len(e.vitals) + len(e.allergies) + len(e.conditions)


NOT_CURRENT = {"inactive", "resolved", "remission"}


def _recency(day: str | None) -> tuple[bool, str]:
    """Newer sorts higher; an undated document counts as the oldest."""
    return (day is not None, day or "")


def _group(docs: list[InDocument], kind: str) -> list[dict]:
    """Allergies or conditions grouped by normalized name; the newest document's entry gives the details."""
    groups: dict[str, dict] = {}
    for d in docs:
        day = _iso_date(d.extraction.report_date)
        for x in getattr(d.extraction, kind):
            raw = x.substance if kind == "allergies" else x.name
            if not _present(raw):
                continue
            name = raw.strip()
            g = groups.setdefault(normalize_name(normalize_digits(name)),
                                  {"names": [], "ids": [], "best": None, "last": None, "pages": []})
            if name not in g["names"]:
                g["names"].append(name)
            if d.document_id not in g["ids"]:
                g["ids"].append(d.document_id)
            _add_page(g["pages"], d.document_id, x.page)
            if g["best"] is None or _recency(day) >= g["best"][0]:
                g["best"] = (_recency(day), name, x)
            if day and (g["last"] is None or day > g["last"]):
                g["last"] = day
    return [{"key": k, **g} for k, g in groups.items()]


def build_record(req: BuildRecordRequest, *, request_id: str, max_documents: int, max_items: int) -> RecordResponse:
    docs = req.documents
    if len(docs) > max_documents:
        raise ServiceError("too_many_items", f"At most {max_documents} documents per record.")
    total = sum(_items(d.extraction) for d in docs)
    if total > max_items:
        raise ServiceError("too_many_items", f"At most {max_items} results, medicines, vitals, allergies and "
                                             "conditions per record.")
    if len({d.document_id for d in docs}) != len(docs):
        raise ServiceError("invalid_request", "Each document_id must appear once.")

    catalog = default_catalog()
    reasons: list[str] = []

    def flag(code: str) -> None:
        if code not in reasons:
            reasons.append(code)

    # ---- timeline + duplicates ----
    timeline: list[TimelineDocument] = []
    seen_sig: dict[tuple, str] = {}
    for d in docs:
        e = d.extraction
        sig = _signature(d)
        dup = seen_sig.get(sig) if _items(e) else None
        seen_sig.setdefault(sig, d.document_id)
        if dup:
            flag("duplicate_documents")
        needs = e.needs_review if e.needs_review is not None else d.needs_review
        if needs:
            flag("source_needs_review")
        timeline.append(TimelineDocument(document_id=d.document_id, date=_iso_date(e.report_date),
                                         document_type=e.document_type, organization=e.organization,
                                         n_labs=len(e.labs), n_medications=len(e.medications),
                                         n_vitals=len(e.vitals), n_allergies=len(e.allergies),
                                         n_conditions=len(e.conditions), needs_review=needs, duplicate_of=dup,
                                         source=d.source))

    # ---- tests ----
    tests: dict[tuple[str, str], _Test] = {}
    for d in docs:
        day = _iso_date(d.extraction.report_date)
        for lab in d.extraction.labs:
            if not _present(lab.test_name):
                if _present(lab.value):
                    flag("results_without_test_name")
                continue
            name = lab.test_name.strip()  # type: ignore[union-attr]
            cat = catalog.canonical_for(name, lab.unit)
            identity = f"cat:{cat}" if cat else f"name:{normalize_name(name)}"
            unit = normalize_unit(lab.unit or "")
            t = tests.setdefault((identity, unit), _Test(identity, cat, catalog.tests[cat].display if cat else None))
            t.names[name] += 1
            if _present(lab.unit):
                t.units[lab.unit.strip()] += 1  # type: ignore[union-attr]
            k = _when_key(day)
            if t.latest_name is None or k >= t.latest_name[0]:
                t.latest_name = (k, name)
            if day is None:
                flag("undated_results")
            value = lab.value.strip() if _present(lab.value) else None
            pkey = (day, _value_key(value))
            if pkey in t.points:
                p = t.points[pkey]
                if d.document_id not in p.document_ids:
                    p.document_ids.append(d.document_id)
                p.reference_range = p.reference_range or lab.reference_range
                p.flag = p.flag or lab.flag
            else:
                p = t.points[pkey] = ResultPoint(date=day, value=value, reference_range=lab.reference_range,
                                                 flag=lab.flag, document_ids=[d.document_id])
            _add_page(p.pages, d.document_id, lab.page)

    identities = Counter(i for i, _ in tests)
    series: list[TestSeries] = []
    for (identity, unit), t in tests.items():
        if identities[identity] > 1:
            flag("same_test_in_different_units")
        points = sorted(t.points.values(), key=lambda p: (_when_key(p.date), p.document_ids[0]))
        by_date: dict[str, set[str]] = {}
        for p in points:
            if p.date and p.value is not None:
                by_date.setdefault(p.date, set()).add(_value_key(p.value))
        conflicts = sorted(dt for dt, vals in by_date.items() if len(vals) > 1)
        if conflicts:
            flag("conflicting_values")
        dated = [p for p in points if p.date]
        name = t.display or (t.latest_name[1] if t.latest_name else next(iter(t.names)))
        series.append(TestSeries(
            test_key=f"{identity}|{unit}", name=name, other_names=sorted(n for n in t.names if n != name),
            catalog_id=t.catalog_id, unit=_unit_label(t.units), results=points,
            latest=dated[-1] if dated else None, change=_change(points), conflicting_dates=conflicts))
    series.sort(key=lambda s: (s.latest is None, "" if s.latest is None else _neg(s.latest.date), s.name.casefold()))

    # ---- medications ----
    meds: dict[str, dict] = {}
    for d in docs:
        day = _iso_date(d.extraction.report_date)
        for m in d.extraction.medications:
            if not _present(m.name):
                continue
            name = m.name.strip()  # type: ignore[union-attr]
            g = meds.setdefault(medication_key(name), {"names": Counter(), "entries": {}, "latest": None})
            g["names"][name] += 1
            if g["latest"] is None or _when_key(day) >= g["latest"][0]:
                g["latest"] = (_when_key(day), name)
            ek = (_value_key(m.dosage), _value_key(m.frequency), _value_key(m.route))
            ent: MedicationEntry | None = g["entries"].get(ek)
            if ent is None:
                g["entries"][ek] = MedicationEntry(dosage=m.dosage, frequency=m.frequency, route=m.route,
                                                   duration=m.duration, instructions=m.instructions,
                                                   first_seen=day, last_seen=day, document_ids=[d.document_id])
                _add_page(g["entries"][ek].pages, d.document_id, m.page)
                continue
            _add_page(ent.pages, d.document_id, m.page)
            if d.document_id not in ent.document_ids:
                ent.document_ids.append(d.document_id)
            if day and (ent.first_seen is None or day < ent.first_seen):
                ent.first_seen = day
            if day and (ent.last_seen is None or day > ent.last_seen):
                ent.last_seen = day
            ent.duration = ent.duration or m.duration
            ent.instructions = ent.instructions or m.instructions
    med_series: list[MedicationSeries] = []
    for key, g in meds.items():
        hist = sorted(g["entries"].values(), key=lambda e: _when_key(e.first_seen))
        lasts = [e.last_seen for e in hist if e.last_seen]
        name = g["latest"][1]
        med_series.append(MedicationSeries(medication_key=key, name=name,
                                           other_names=sorted(n for n in g["names"] if n != name), history=hist,
                                           last_seen=max(lasts) if lasts else None))
    med_series.sort(key=lambda s: (s.last_seen is None, _neg(s.last_seen or ""), s.name.casefold()))

    # ---- vitals ----
    vit: dict[tuple[str, str], dict] = {}
    for d in docs:
        for v in d.extraction.vitals:
            if not _present(v.name):
                continue
            g = vit.setdefault((normalize_name(v.name), normalize_unit(v.unit or "")),  # type: ignore[arg-type]
                               {"name": v.name.strip(), "unit": v.unit, "readings": {}})  # type: ignore[union-attr]
            r = g["readings"].setdefault((v.measured_at, _value_key(v.value)),
                                         VitalReading(measured_at=v.measured_at, value=v.value))
            if d.document_id not in r.document_ids:
                r.document_ids.append(d.document_id)
    vital_series = []
    for (nk, uk), g in vit.items():
        rs = sorted(g["readings"].values(), key=lambda r: _when_key(r.measured_at))
        dated = [r for r in rs if r.measured_at]
        vital_series.append(VitalSeries(vital_key=f"{nk}|{uk}", name=g["name"], unit=g["unit"], readings=rs,
                                        latest=dated[-1] if dated else None))
    vital_series.sort(key=lambda s: s.name.casefold())

    # ---- allergies and conditions ----
    allergies = []
    for g in _group(docs, "allergies"):
        _, name, a = g["best"]
        allergies.append(AllergyEntry(allergy_key=g["key"], substance=name,
                                      other_names=sorted(n for n in g["names"] if n != name), category=a.category,
                                      criticality=a.criticality, reactions=a.reactions,
                                      clinical_status=a.clinical_status, verification_status=a.verification_status,
                                      recorded_at=a.recorded_at, last_seen=g["last"], document_ids=g["ids"],
                                      pages=g["pages"]))
    allergies.sort(key=lambda x: ((x.clinical_status or "") in NOT_CURRENT, x.substance.casefold()))
    conditions = []
    for g in _group(docs, "conditions"):
        _, name, c = g["best"]
        conditions.append(ConditionEntry(condition_key=g["key"], name=name,
                                         other_names=sorted(n for n in g["names"] if n != name), category=c.category,
                                         clinical_status=c.clinical_status, verification_status=c.verification_status,
                                         onset=c.onset, recorded_at=c.recorded_at, last_seen=g["last"],
                                         document_ids=g["ids"], pages=g["pages"]))
    conditions.sort(key=lambda x: ((x.clinical_status or "") in NOT_CURRENT, x.last_seen is None,
                                   _neg(x.last_seen or ""), x.name.casefold()))

    timeline.sort(key=lambda t: (t.date is None, _neg(t.date or "")))  # stable: same date keeps send order
    return RecordResponse(request_id=request_id, documents=timeline, tests=series, medications=med_series,
                          vitals=vital_series, allergies=allergies, conditions=conditions, review_reasons=reasons)


def _neg(iso: str) -> str:
    """Sort ISO dates newest first inside an ascending sort."""
    return "".join(chr(0x10FFFF - ord(c)) for c in iso)
