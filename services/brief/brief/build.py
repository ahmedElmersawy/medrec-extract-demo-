"""Brief content from a Layer 1 record and the patient's input. Fixed rules only (spec section 4): no model, no
interpretation, values as printed, nothing invented. The same input always gives the same content."""

from __future__ import annotations

import calendar
import re
from collections import defaultdict
from collections.abc import Callable
from datetime import date

from brief.errors import ServiceError
from brief.labels import CHANNELS, CHECKS, fmt_date, is_arabic
from brief.schemas import (
    Appendix,
    AppendixTest,
    BriefContent,
    Check,
    InMedication,
    InTest,
    InVisit,
    InVital,
    MedRow,
    Page1,
    PatientText,
    RecordedRow,
    ResultCell,
    Source,
    TestRow,
    VisitBriefRequest,
    VisitRow,
    VitalRow,
)

PAGE1_UNCONFIRMED = 5
PAGE1_VITALS = 4
PAGE1_CHECKS = 3
PAGE1_ALLERGIES = 8  # beyond 8: appendix. Moved off page 1 to make it fit only as the last resort (pdf.fit_page1)
PAGE1_CONDITIONS = 6
MAX_VISITS = 3

# (text, target language) -> translation, or None when it failed / is off.
Translator = Callable[[str, str], "str | None"]


def months_before(d: date, months: int) -> date:
    y, m = divmod(d.year * 12 + d.month - 1 - months, 12)
    m += 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _iso(s: str | None) -> str | None:
    """The ISO date at the start of s (YYYY-MM-DD), else None."""
    if s and len(s) >= 10 and s[4] == "-" and s[7] == "-" and s[:4].isdigit():
        try:
            return date.fromisoformat(s[:10]).isoformat()
        except ValueError:
            return None
    return None


def name_key(name: str) -> tuple:
    """A to Z, numbers in number order ('Test 2' before 'Test 10')."""
    return tuple((0, int(x), "") if x.isdigit() else (1, 0, x) for x in re.split(r"(\d+)", name.casefold()) if x)


def _in_period(d: str | None, start: str, end: str) -> bool:
    iso = _iso(d)
    return iso is not None and start <= iso <= end


def _newest_first(key: str | None) -> tuple[int, str]:
    iso = _iso(key)
    return (0, "".join(chr(0x10FFFF - ord(c)) for c in iso)) if iso else (1, "")


def target_language(text: str, brief_language: str) -> str | None:
    """Which language to translate the patient's text into, or None when no translation is needed."""
    src = "ar" if is_arabic(text) else "en"
    if brief_language == "both":
        return "en" if src == "ar" else "ar"
    return None if src == brief_language else brief_language


def _patient_text(field: str, text: str | None, lang: str, translate: Translator | None) -> PatientText | None:
    if not text or not text.strip():
        return None
    text = text.strip()
    src = "ar" if is_arabic(text) else "en"
    tgt = target_language(text, lang)
    out = PatientText(field=field, original=text, original_language=src)  # type: ignore[arg-type]
    if tgt and translate is not None:
        tr = translate(text, tgt)
        if tr and tr.strip() and tr.strip() != text:
            out.translation, out.translation_language = tr.strip(), tgt  # type: ignore[assignment]
        else:
            out.translation_failed = True
    return out


class _Sources:
    def __init__(self, req: VisitBriefRequest) -> None:
        docs = req.record.documents
        self.n = {d.document_id: i + 1 for i, d in enumerate(docs)}
        self.list = [Source(n=i + 1, document_id=d.document_id, date=_iso(d.date) or d.date,
                            document_type=d.document_type, organization=d.organization,
                            duplicate_of=self.n.get(d.duplicate_of) if d.duplicate_of else None,
                            channel=d.source.channel if d.source and d.source.channel in CHANNELS else None)
                     for i, d in enumerate(docs)]

    def __call__(self, ids: list[str]) -> list[int]:
        return sorted({self.n[i] for i in ids if i in self.n})


def window_label(start: date, end: date, today: date) -> tuple[str, str]:
    """'Last 30 days' when the window ends today and is 7, 14, 30, 60, 90 or 180 days long; else the dates."""
    days = (end - start).days
    if end == today and days in (7, 14, 30, 60, 90, 180):
        return f"Last {days} days", f"آخر {days} يومًا"
    if start == end:
        return fmt_date(start.isoformat(), "en") or "", fmt_date(start.isoformat(), "ar") or ""
    return (f"{fmt_date(start.isoformat(), 'en')} – {fmt_date(end.isoformat(), 'en')}",
            f"{fmt_date(start.isoformat(), 'ar')} – {fmt_date(end.isoformat(), 'ar')}")


def _point_in(t: InTest, start: str, end: str):
    """The newest result dated inside the window (the record's latest when it is inside), or None."""
    if t.latest is not None and _in_period(t.latest.date, start, end):
        return t.latest
    inside = [p for p in t.results if _in_period(p.date, start, end)]
    return max(inside, key=lambda p: _iso(p.date) or "") if inside else None


def _test_row(t: InTest, src: _Sources, pinned: bool, point=None) -> TestRow:
    latest = point if point is not None else t.latest
    prev_v = prev_d = None
    if t.change is not None and latest is not None and t.change.to_date == latest.date:
        prev_v, prev_d = t.change.from_value, t.change.from_date
    elif latest is not None:
        dated = sorted((p for p in t.results if p.date and p.date < (latest.date or "")), key=lambda p: p.date or "")
        if dated:
            prev_v, prev_d = dated[-1].value, dated[-1].date
    ch = t.change if (t.change is not None and latest is not None and t.change.to_date == latest.date
                      and prev_d == t.change.from_date) else None
    return TestRow(test_key=t.test_key, name=t.name, unit=t.unit,
                   value=latest.value if latest else None, date=latest.date if latest else None,
                   flag=latest.flag if latest else None,
                   reference_range=latest.reference_range if latest else None,
                   previous_value=prev_v, previous_date=prev_d,
                   difference=ch.difference if ch else None, percent=ch.percent if ch else None,
                   days=ch.days if ch else None, sources=src(latest.document_ids) if latest else [], pinned=pinned)


def _appendix_test(t: InTest, src: _Sources) -> AppendixTest:
    pts = sorted(t.results, key=lambda p: _newest_first(p.date))
    return AppendixTest(test_key=t.test_key, name=t.name, unit=t.unit,
                        results=[ResultCell(date=p.date, value=p.value, flag=p.flag,
                                            reference_range=p.reference_range, sources=src(p.document_ids))
                                 for p in pts])


def _med_row(m: InMedication, src: _Sources, confirmed: bool) -> MedRow:
    e = m.history[-1] if m.history else None
    return MedRow(medication_key=m.medication_key, name=m.name, dosage=e.dosage if e else None,
                  frequency=e.frequency if e else None, route=e.route if e else None,
                  last_seen=m.last_seen, sources=src(e.document_ids) if e else [], confirmed=confirmed)


def _vital_rows(v: InVital, src: _Sources, start: str, end: str) -> tuple[VitalRow | None, list[VitalRow]]:
    """The page-1 row (newest reading in the window, with the reading before it) and one appendix row per
    reading."""
    rows = [VitalRow(vital_key=v.vital_key, name=v.name, unit=v.unit, value=r.value, date=r.measured_at,
                     previous_value=None, previous_date=None, sources=src(r.document_ids))
            for r in sorted(v.readings, key=lambda r: _newest_first(r.measured_at))]
    latest = v.latest if v.latest is not None and _in_period(v.latest.measured_at, start, end) else None
    if latest is None:
        inside = [r for r in v.readings if _in_period(r.measured_at, start, end)]
        latest = max(inside, key=lambda r: _iso(r.measured_at) or "") if inside else None
    if latest is None:
        return None, rows
    dated = sorted((r for r in v.readings if r.measured_at and (_iso(r.measured_at) or "") < (_iso(latest.measured_at) or "")),
                   key=lambda r: _iso(r.measured_at) or "")
    prev = dated[-1] if dated else None
    return VitalRow(vital_key=v.vital_key, name=v.name, unit=v.unit, value=latest.value, date=latest.measured_at,
                    previous_value=prev.value if prev else None, previous_date=prev.measured_at if prev else None,
                    sources=src(latest.document_ids)), rows


# Page 1 shows these first (spec: blood pressure, heart rate, weight, then others). English and Arabic names.
VITAL_ORDER = [("blood pressure", "bp", "ضغط"), ("heart rate", "pulse", "نبض"), ("weight", "وزن"), ("bmi", "كتلة"),
               ("temperature", "حرارة"), ("respiratory", "تنفس"), ("spo2", "oxygen", "أكسجين")]


def vital_rank(name: str) -> int:
    n = name.casefold()
    for i, words in enumerate(VITAL_ORDER):
        if any(w == n or (len(w) > 3 and w in n) for w in words):
            return i
    return len(VITAL_ORDER)


def _med_text(m) -> str:
    return " ".join(x for x in (m.name, m.dosage, m.frequency) if x)


def _recorded_rows(req: VisitBriefRequest, src: _Sources) -> list[RecordedRow]:
    """Allergies, then conditions, in the record's order (current first, then inactive / resolved). As written."""
    rec = req.record
    return [RecordedRow(kind="allergy", key=a.allergy_key, name=a.substance, details=a.reactions,
                        status=a.clinical_status, verification=a.verification_status, last_seen=a.last_seen,
                        sources=src(a.document_ids)) for a in rec.allergies] + \
        [RecordedRow(kind="condition", key=c.condition_key, name=c.name, details=c.onset, status=c.clinical_status,
                     verification=c.verification_status, last_seen=c.last_seen, sources=src(c.document_ids))
         for c in rec.conditions]


def _visit_row(v: InVisit) -> VisitRow:
    by: dict[str, list[str]] = defaultdict(list)
    for m in v.medications:
        if m.name:
            by[m.context or "mentioned"].append(_med_text(m))
    return VisitRow(date=_iso(v.date) or v.date, clinic=v.clinic, title=v.visit_title,
                    assessment=v.preliminary_assessment, started=by["prescribed"], changed=by["changed"],
                    stopped=by["stopped"], tests_ordered=[t.name for t in v.ordered_tests if t.name])


def _check(code: str, **kw: object) -> Check:
    en, ar = CHECKS[code]

    def fill(tpl: str, lang: str) -> str:
        vals = {k: (fmt_date(str(x), lang) if k == "date" else x) for k, x in kw.items()}
        return tpl.format(**vals)

    return Check(code=code, en=fill(en, "en"), ar=fill(ar, "ar"))


def _checks(req: VisitBriefRequest, n_unconfirmed: int) -> list[Check]:
    rec = req.record
    out: list[Check] = []
    for t in rec.tests:
        for d in t.conflicting_dates:
            out.append(_check("conflicting_values", test=t.name, date=d))
    undated = sum(1 for t in rec.tests for p in t.results if not p.date)
    if undated:
        out.append(_check("undated_results", n=undated))
    units: dict[str, set[str]] = defaultdict(set)
    shown: dict[str, str] = {}
    for t in rec.tests:
        k = t.name.casefold().strip()
        units[k].add((t.unit or "").casefold())
        shown.setdefault(k, t.name)
    for k, us in units.items():
        if len(us) > 1:
            out.append(_check("same_test_in_different_units", test=shown[k]))
    dups = sum(1 for d in rec.documents if d.duplicate_of)
    if dups:
        out.append(_check("duplicate_documents", n=dups))
    hard = sum(1 for d in rec.documents if d.needs_review)
    if hard:
        out.append(_check("source_needs_review", n=hard))
    if "results_without_test_name" in rec.review_reasons:
        out.append(_check("results_without_test_name"))
    if n_unconfirmed:
        out.append(_check("unconfirmed_medicines", n=n_unconfirmed))
    return out


def _med_in(m: InMedication, start: str, end: str) -> bool:
    """Seen in a document dated inside the window, or prescribed over a span that overlaps it."""
    if _in_period(m.last_seen, start, end):
        return True
    for e in m.history:
        a, b = _iso(e.first_seen), _iso(e.last_seen)
        if any(_in_period(x, start, end) for x in (a, b)) or (a and b and a <= start and b >= end):
            return True
    return False


def build_brief(req: VisitBriefRequest, *, as_of: date, translate: Translator | None = None,
                today: date | None = None) -> BriefContent:
    """as_of: the brief date when no time_window is given. today: for the window's label (default: as_of)."""
    o, p, rec = req.options, req.patient, req.record
    lang = o.language
    if o.time_window is not None:
        d_start, d_end, months = o.time_window.start_date, o.time_window.end_date, None
    else:
        d_start, d_end, months = months_before(as_of, o.period_months), as_of, o.period_months
    end, start = d_end.isoformat(), d_start.isoformat()
    if months is None:
        label_en, label_ar = window_label(d_start, d_end, today or as_of)
    else:
        label_en, label_ar = f"{months} months", f"{months} شهرًا"
    src = _Sources(req)

    # ---- E. results ----
    hidden, pinned = set(p.hidden_tests), list(dict.fromkeys(p.pinned_tests))
    by_key = {t.test_key: t for t in rec.tests}
    picked: list[TestRow] = [_test_row(by_key[k], src, True, _point_in(by_key[k], start, end)) for k in pinned
                             if k in by_key and k not in hidden and by_key[k].latest is not None]
    recent = [(t, pt) for t in rec.tests if t.test_key not in hidden and t.test_key not in pinned
              and (pt := _point_in(t, start, end)) is not None]
    recent.sort(key=lambda x: (_newest_first(x[1].date), name_key(x[0].name)))
    candidates = picked + [_test_row(t, src, False, pt) for t, pt in recent]
    page1_tests = candidates[:o.max_tests]
    more_tests = len(candidates) - len(page1_tests)

    # ---- C. medicines ----
    confirmed_keys = set(p.confirmed_medications)
    meds_sorted = sorted(rec.medications, key=lambda m: (_newest_first(m.last_seen), name_key(m.name)))
    confirmed = [_med_row(m, src, True) for m in meds_sorted if m.medication_key in confirmed_keys]
    unconfirmed_all = [_med_row(m, src, False) for m in meds_sorted
                       if m.medication_key not in confirmed_keys and _med_in(m, start, end)]
    others = [x.strip() for x in p.other_medications if x and x.strip()]

    # ---- F. vitals ----
    vit_latest: list[VitalRow] = []
    vit_all: list[VitalRow] = []
    for v in rec.vitals:
        row, rows = _vital_rows(v, src, start, end)
        vit_all.extend(rows)
        if row is not None:
            vit_latest.append(row)
    vit_latest.sort(key=lambda r: (vital_rank(r.name), _newest_first(r.date), name_key(r.name)))

    # ---- G. visits (only those the patient picked; newest first) ----
    visits = sorted(req.visits, key=lambda v: _newest_first(v.date))[:MAX_VISITS]

    # ---- B, D. what the patient typed ----
    texts = [x for x in (_patient_text("reason", p.reason, lang, translate),
                         _patient_text("symptoms", p.symptoms, lang, translate)) if x]
    texts += [x for i, q in enumerate(p.questions)
              if (x := _patient_text(f"question_{i + 1}", q, lang, translate))]
    allergies = _patient_text("allergies", p.allergies, lang, translate)
    conditions = _patient_text("conditions", p.conditions, lang, translate)

    # ---- draft (D128): allergies and conditions from the documents, apart from what the patient typed ----
    recorded = _recorded_rows(req, src) if o.show_recorded_allergies_conditions else []
    rec_allergies = [r for r in recorded if r.kind == "allergy"]
    rec_conditions = [r for r in recorded if r.kind == "condition"]
    page1_recorded = rec_allergies[:PAGE1_ALLERGIES] + rec_conditions[:PAGE1_CONDITIONS]

    if not (rec.tests or rec.medications or rec.vitals or texts or others or visits or allergies or conditions
            or recorded):
        raise ServiceError("nothing_to_show", "There is nothing to put in the brief: no results, medicines, vital "
                                              "signs, visits or text from the patient.")

    checks = _checks(req, len(unconfirmed_all))
    appendix_tests = [_appendix_test(t, src) for t in sorted(
        rec.tests, key=lambda t: (_newest_first(t.latest.date if t.latest else None), name_key(t.name)))
        if t.test_key not in hidden]
    return BriefContent(
        language=lang, as_of=end, period_from=start, period_months=months, period_label_en=label_en,
        period_label_ar=label_ar, one_page=o.one_page,
        name=p.name if o.show_identity and p.name else None, age=p.age if o.show_identity and p.age else None,
        patient_text=texts, allergies=allergies, conditions=conditions,
        page1=Page1(tests=page1_tests, confirmed_medications=confirmed, other_medications=others,
                    unconfirmed_medications=unconfirmed_all[:PAGE1_UNCONFIRMED], vitals=vit_latest[:PAGE1_VITALS],
                    checks=checks[:PAGE1_CHECKS], more_tests=more_tests,
                    more_unconfirmed=max(0, len(unconfirmed_all) - PAGE1_UNCONFIRMED),
                    recorded=page1_recorded, more_recorded=len(recorded) - len(page1_recorded)),
        appendix=Appendix(tests=appendix_tests,
                          medications=[_med_row(m, src, m.medication_key in confirmed_keys) for m in meds_sorted],
                          vitals=vit_all, visits=[_visit_row(v) for v in visits], checks=checks,
                          documents=src.list, recorded=recorded))
