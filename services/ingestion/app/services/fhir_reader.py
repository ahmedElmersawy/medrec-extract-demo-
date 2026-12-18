"""FHIR JSON -> the same internal ExtractionResult the model branches produce. Deterministic: no model call.

Accepted: a FHIR R4 (also STU3/R5 where the fields match) JSON resource, a Bundle (any type, nested Bundles
included), or NDJSON (one resource per line, as in FHIR bulk export).
Read:     Observation (laboratory, or no category) and DiagnosticReport -> labs;
          Observation (vital-signs) -> vitals; MedicationRequest / MedicationStatement -> medications;
          AllergyIntolerance -> allergies; Condition -> conditions (e.g. an International Patient Summary).
          Allergies and conditions marked entered-in-error or refuted are skipped, with a warning.
Ignored:  everything else. Patient, Practitioner and other people's details are never copied to the output.

Values are copied as written in the JSON: decimals keep their digits ("5.10" stays "5.10"), nothing is
converted, and no normal/abnormal judgement is added (`flag` is the source's own interpretation code).
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field

from app.errors import ServiceError
from app.services.result import Allergy, Condition, ExtractionResult, Lab, Medication, PageRoute, Vital

LAB_CATEGORY = "laboratory"
VITAL_CATEGORY = "vital-signs"
LAB_DR_CATEGORIES = {"LAB", "laboratory", "HM", "CH", "MB", "SP", "CP", "SR", "IMM", "BLB", "VR", "CUS", "HEM"}
RAD_DR_CATEGORIES = {"RAD", "imaging", "radiology", "CT", "MR", "US", "XR", "NMR", "NMS", "RX", "VUS"}
SKIP_STATUS = {"entered-in-error", "cancelled"}
SKIP_VERIFICATION = {"entered-in-error", "refuted"}  # AllergyIntolerance / Condition verificationStatus
NOT_FINAL_STATUS = {"registered", "preliminary"}
UNITS = {"s": "second", "min": "minute", "h": "hour", "d": "day", "wk": "week", "mo": "month", "a": "year"}
ARABIC = re.compile(r"[؀-ۿ]")
LATIN = re.compile(r"[A-Za-z]")


def looks_like_fhir(data: bytes) -> str | None:
    """'fhir' for FHIR JSON/NDJSON, 'fhir_xml' for FHIR XML, None otherwise. Cheap: the first 4 KB only."""
    head = data[:4096].lstrip(b"\xef\xbb\xbf \t\r\n")
    if head.startswith(b"{") and b'"resourceType"' in head:
        return "fhir"
    if head.startswith(b"<") and b"http://hl7.org/fhir" in head:
        return "fhir_xml"
    return None


def _no_constants(name: str) -> None:
    raise ValueError(name)


def _loads(text: str) -> object:
    # Numbers stay strings: FHIR decimals are significant as written ("5.10" must not become 5.1).
    return json.loads(text, parse_float=str, parse_int=str, parse_constant=_no_constants)


def parse(data: bytes) -> list[dict]:
    """Bytes -> top-level resources. Raises ServiceError (fail closed) when it is not FHIR JSON."""
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ServiceError("corrupt_file", "The FHIR file is not valid UTF-8 text.") from e
    try:
        try:
            doc = _loads(text)
            items = doc if isinstance(doc, list) else [doc]
        except json.JSONDecodeError as e:
            if "Extra data" not in e.msg:
                raise
            items = [_loads(line) for line in text.splitlines() if line.strip()]  # NDJSON (bulk export)
    except (ValueError, RecursionError) as e:  # JSONDecodeError is a ValueError
        raise ServiceError("corrupt_file", "The FHIR JSON could not be read.") from e
    if not items or not all(isinstance(x, dict) and isinstance(x.get("resourceType"), str) for x in items):
        raise ServiceError("unsupported_file_type", "The JSON is not FHIR: every resource needs a resourceType.")
    return items  # type: ignore[return-value]


# ---------- small readers ----------

def _s(v: object) -> str | None:
    if v is None or isinstance(v, (dict, list)):
        return None
    if isinstance(v, bool):
        return "true" if v else "false"
    s = str(v).strip()
    return s or None


def _list(v: object) -> list:
    return v if isinstance(v, list) else ([v] if isinstance(v, dict) else [])


def _concept(cc: object) -> str | None:
    """CodeableConcept -> its text, else the first coding's display, else its code."""
    if not isinstance(cc, dict):
        return None
    if _s(cc.get("text")):
        return _s(cc["text"])
    for c in _list(cc.get("coding")):
        if isinstance(c, dict) and _s(c.get("display")):
            return _s(c["display"])
    for c in _list(cc.get("coding")):
        if isinstance(c, dict) and _s(c.get("code")):
            return _s(c["code"])
    return None


def _codes(ccs: object) -> set[str]:
    out: set[str] = set()
    for cc in _list(ccs):
        if isinstance(cc, dict):
            out |= {str(c.get("code")) for c in _list(cc.get("coding")) if isinstance(c, dict) and c.get("code")}
    return out


def _quantity(q: object) -> tuple[str | None, str | None]:
    """Quantity -> (comparator+value, unit)."""
    if not isinstance(q, dict):
        return None, None
    v = _s(q.get("value"))
    if v is not None and _s(q.get("comparator")):
        v = f"{q['comparator']}{v}"
    return v, _s(q.get("unit")) or _s(q.get("code"))


def _range(r: object) -> str | None:
    if not isinstance(r, dict):
        return None
    lo, hi = _quantity(r.get("low"))[0], _quantity(r.get("high"))[0]
    if lo and hi:
        return f"{lo} - {hi}"
    if lo:
        return f">= {lo}"
    if hi:
        return f"<= {hi}"
    return None


def _value(o: dict) -> tuple[str | None, str | None, bool]:
    """Observation/component value -> (value, unit, read_ok). read_ok is False for value types not read."""
    if "valueQuantity" in o:
        v, u = _quantity(o["valueQuantity"])
        return v, u, True
    for k in ("valueString", "valueInteger", "valueBoolean", "valueDateTime", "valueTime"):
        if k in o:
            return _s(o[k]), None, True
    if "valueCodeableConcept" in o:
        return _concept(o["valueCodeableConcept"]), None, True
    if "valueRange" in o:
        r = o["valueRange"] if isinstance(o["valueRange"], dict) else {}
        unit = _quantity(r.get("low"))[1] or _quantity(r.get("high"))[1]
        return _range(r), unit, True
    if "valueRatio" in o:
        r = o["valueRatio"] if isinstance(o["valueRatio"], dict) else {}
        n, nu = _quantity(r.get("numerator"))
        d, du = _quantity(r.get("denominator"))
        return (f"{n}/{d}" if n and d else None), (f"{nu}/{du}" if nu and du else nu), True
    if any(k.startswith("value") for k in o):
        return None, None, False  # valueSampledData, valueAttachment, valuePeriod...: not read
    return None, None, True


def _ref_range(o: dict) -> str | None:
    parts = []
    for rr in _list(o.get("referenceRange")):
        if not isinstance(rr, dict):
            continue
        txt = _s(rr.get("text")) or _range(rr)
        if txt:
            parts.append(txt)
    return "; ".join(parts) or None


def _flag(o: dict) -> str | None:
    for cc in _list(o.get("interpretation")):
        if isinstance(cc, dict):
            for c in _list(cc.get("coding")):
                if isinstance(c, dict) and _s(c.get("code")):
                    return _s(c["code"])
            if _s(cc.get("text")):
                return _s(cc["text"])
    return None


def _date(r: dict, *keys: str) -> str | None:
    for k in keys:
        v = r.get(k)
        if isinstance(v, dict):  # effectivePeriod
            v = v.get("start")
        if _s(v):
            return _s(v)
    return None


# ---------- the bundle index ----------

@dataclass
class _Index:
    resources: list[dict] = field(default_factory=list)  # every resource, in file order
    by_ref: dict[str, dict] = field(default_factory=dict)  # "Type/id" and fullUrl -> resource

    def resolve(self, ref: object, owner: dict | None = None) -> dict | None:
        if not isinstance(ref, dict):
            return None
        r = _s(ref.get("reference"))
        if not r:
            return None
        if r.startswith("#") and owner is not None:
            for c in _list(owner.get("contained")):
                if isinstance(c, dict) and c.get("id") == r[1:]:
                    return c
            return None
        if r in self.by_ref:
            return self.by_ref[r]
        m = re.search(r"([A-Za-z]+/[A-Za-z0-9\-.]{1,64})(/_history/.*)?$", r)  # absolute URL to a resource
        return self.by_ref.get(m.group(1)) if m else None


def _walk(items: list[dict], limit: int) -> _Index:
    idx = _Index()

    def add(res: dict, full_url: str | None, depth: int) -> None:
        if depth > 5:
            raise ServiceError("corrupt_file", "The FHIR Bundles are nested too deeply.")
        if len(idx.resources) >= limit:
            raise ServiceError("too_many_resources", f"The FHIR data has more than {limit} resources.")
        idx.resources.append(res)
        rt, rid = res.get("resourceType"), _s(res.get("id"))
        if rid:
            idx.by_ref.setdefault(f"{rt}/{rid}", res)
        if full_url:
            idx.by_ref.setdefault(full_url, res)
        if rt == "Bundle":
            for e in _list(res.get("entry")):
                if isinstance(e, dict) and isinstance(e.get("resource"), dict) and e["resource"].get("resourceType"):
                    add(e["resource"], _s(e.get("fullUrl")), depth + 1)

    for it in items:
        add(it, None, 0)
    return idx


# ---------- labs ----------

def _is_lab_observation(o: dict) -> bool:
    codes = _codes(o.get("category"))
    return not codes or LAB_CATEGORY in codes


def _observation_rows(o: dict, idx: _Index, seen: set[int], notes: dict[str, int], depth: int = 0) -> Iterator[Lab]:
    if id(o) in seen or depth > 5:
        return
    seen.add(id(o))
    if o.get("status") in SKIP_STATUS:
        notes["skipped_entered_in_error"] += 1
        return
    if o.get("status") in NOT_FINAL_STATUS:
        notes["not_final"] += 1
    name = _concept(o.get("code"))
    value, unit, ok = _value(o)
    if not ok:
        notes["value_type_not_read"] += 1
    members = [m for m in (idx.resolve(r, o) for r in _list(o.get("hasMember"))) if m]
    comps = [c for c in _list(o.get("component")) if isinstance(c, dict)]
    if value is not None or not (members or comps):
        yield Lab(name, value, unit, _ref_range(o), _flag(o), 1)
    for c in comps:  # e.g. a panel written as components
        cv, cu, cok = _value(c)
        if not cok:
            notes["value_type_not_read"] += 1
        yield Lab(_concept(c.get("code")), cv, cu, _ref_range(c), _flag(c), 1)
    for m in members:  # a panel: the member results are the rows
        yield from _observation_rows(m, idx, seen, notes, depth + 1)


def _vital_rows(o: dict, notes: dict[str, int]) -> list[Vital]:
    if o.get("status") in SKIP_STATUS:
        notes["skipped_entered_in_error"] += 1
        return []
    when = _date(o, "effectiveDateTime", "effectivePeriod", "effectiveInstant", "issued")
    value, unit, _ = _value(o)
    rows = [Vital(_concept(o.get("code")), value, unit, when)] if value is not None or not o.get("component") else []
    for c in _list(o.get("component")):  # blood pressure: systolic + diastolic
        if isinstance(c, dict):
            cv, cu, _ = _value(c)
            rows.append(Vital(_concept(c.get("code")), cv, cu, when))
    return rows


# ---------- medications ----------

def _med_name(m: dict, idx: _Index) -> str | None:
    if "medicationCodeableConcept" in m:
        return _concept(m["medicationCodeableConcept"])
    ref = m.get("medicationReference")
    med = m.get("medication")  # R5: CodeableReference
    if isinstance(med, dict):
        if "concept" in med:
            return _concept(med["concept"])
        ref = med.get("reference")
    target = idx.resolve(ref, m)
    if target is not None:
        return _concept(target.get("code"))
    return _s(ref.get("display")) if isinstance(ref, dict) else None


def _frequency(timing: object) -> str | None:
    if not isinstance(timing, dict):
        return None
    if _concept(timing.get("code")):
        return _concept(timing.get("code"))
    rep = timing.get("repeat") if isinstance(timing.get("repeat"), dict) else {}
    f, p, pu = _s(rep.get("frequency")), _s(rep.get("period")), _s(rep.get("periodUnit"))
    if p and pu:
        unit = UNITS.get(pu, pu)
        times = "once" if (f or "1") == "1" else f"{f} times"
        return f"{times} a {unit}" if p == "1" else f"{times} every {p} {unit}s"
    when = rep.get("when")
    return ", ".join(str(w) for w in when if isinstance(w, str)) or None if isinstance(when, list) else None


def _duration(m: dict, dose: dict) -> str | None:
    rep = (dose.get("timing") or {}).get("repeat") if isinstance(dose.get("timing"), dict) else None
    if isinstance(rep, dict) and isinstance(rep.get("boundsDuration"), dict):
        v, u = _quantity(rep["boundsDuration"])
        if v:
            return f"{v} {u}" if u else v
    disp = m.get("dispenseRequest")
    if isinstance(disp, dict):
        v, u = _quantity(disp.get("expectedSupplyDuration"))
        if v:
            return f"{v} {u}" if u else v
    return None


def _medication(m: dict, idx: _Index) -> Medication:
    doses = [d for d in _list(m.get("dosageInstruction") or m.get("dosage")) if isinstance(d, dict)]
    dose = doses[0] if doses else {}
    dosage = None
    for dr in _list(dose.get("doseAndRate")):
        if isinstance(dr, dict):
            if "doseQuantity" in dr:
                v, u = _quantity(dr["doseQuantity"])
                dosage = f"{v} {u}" if v and u else v
            elif "doseRange" in dr:
                dosage = _range(dr["doseRange"])
            if dosage:
                break
    notes: list[str] = []
    for d in doses:
        for txt in (_s(d.get("text")), _s(d.get("patientInstruction")),
                    *(_concept(a) for a in _list(d.get("additionalInstruction")))):
            if txt and txt not in notes:
                notes.append(txt)
        if d.get("asNeededBoolean") is True and "as needed" not in notes:
            notes.append("as needed")
        elif _concept(d.get("asNeededCodeableConcept")):
            notes.append(f"as needed: {_concept(d.get('asNeededCodeableConcept'))}")
    return Medication(name=_med_name(m, idx), dosage=dosage, route=_concept(dose.get("route")),
                      frequency=_frequency(dose.get("timing")), duration=_duration(m, dose),
                      instructions="; ".join(notes) or None, page=1)


# ---------- allergies and conditions ----------

def _status(v: object) -> str | None:
    """A status: a plain code (STU3) or a CodeableConcept (R4/R5) -> its code, else its text."""
    if isinstance(v, str):
        return _s(v)
    if isinstance(v, dict):
        for c in _list(v.get("coding")):
            if isinstance(c, dict) and _s(c.get("code")):
                return _s(c["code"])
        return _s(v.get("text"))
    return None


def _joined(values: list[str | None], sep: str) -> str | None:
    out: list[str] = []
    for v in values:
        if v and v not in out:
            out.append(v)
    return sep.join(out) or None


def _category(r: dict) -> str | None:
    cats: list[str | None] = []
    for c in _list(r.get("category")):
        cats.append(_s(c) if isinstance(c, str) else _status(c))  # AllergyIntolerance: codes; Condition: concepts
    return _joined(cats, ", ")


def _allergy(a: dict) -> Allergy:
    substance = _concept(a.get("code"))
    reactions: list[str | None] = []
    for rx in _list(a.get("reaction")):
        if not isinstance(rx, dict):
            continue
        substance = substance or _concept(rx.get("substance"))
        for m in _list(rx.get("manifestation")):  # R5: CodeableReference {concept}
            reactions.append(_concept(m.get("concept")) if isinstance(m, dict) and "concept" in m else _concept(m))
    return Allergy(substance=substance, category=_category(a), criticality=_s(a.get("criticality")),
                   reactions=_joined(reactions, "; "), clinical_status=_status(a.get("clinicalStatus")),
                   verification_status=_status(a.get("verificationStatus")),
                   recorded_at=_date(a, "recordedDate", "assertedDate", "onsetDateTime", "onsetPeriod"))


def _condition(c: dict) -> Condition:
    onset = _date(c, "onsetDateTime", "onsetPeriod", "onsetString")
    return Condition(name=_concept(c.get("code")), category=_category(c),
                     clinical_status=_status(c.get("clinicalStatus")),
                     verification_status=_status(c.get("verificationStatus")), onset=onset,
                     recorded_at=_date(c, "recordedDate", "assertedDate"))


# ---------- the whole document ----------

def _organization(res: dict, idx: _Index) -> str | None:
    for ref in _list(res.get("performer")):
        target = idx.resolve(ref, res)
        if target is not None and target.get("resourceType") == "Organization" and _s(target.get("name")):
            return _s(target["name"])  # an organization only: never a person's name
    return None


def _language(texts: list[str]) -> str | None:
    ar = any(ARABIC.search(t) for t in texts)
    en = any(LATIN.search(t) for t in texts)
    return "mixed" if ar and en else "ar" if ar else "en" if en else None


def read_fhir(data: bytes, *, max_resources: int) -> ExtractionResult:
    return read_resources(parse(data), max_resources=max_resources)


def read_resources(items: list[dict], *, max_resources: int, branch: str = "fhir",
                   reason: str = "fhir_json") -> ExtractionResult:
    """Already-parsed FHIR resources -> ExtractionResult (one route: `branch`/`reason`)."""
    idx = _walk(items, max_resources)
    notes: dict[str, int] = {"skipped_entered_in_error": 0, "not_final": 0, "value_type_not_read": 0}
    seen: set[int] = set()
    labs: list[Lab] = []
    reports = [r for r in idx.resources if r.get("resourceType") == "DiagnosticReport"]
    dr_codes: set[str] = set()
    for dr in reports:
        if dr.get("status") in SKIP_STATUS:
            notes["skipped_entered_in_error"] += 1
            continue
        dr_codes |= _codes(dr.get("category"))
        for ref in _list(dr.get("result")):
            o = idx.resolve(ref, dr)
            if o is not None and o.get("resourceType") == "Observation":
                labs += _observation_rows(o, idx, seen, notes)
    skipped_other = 0
    vitals: list[Vital] = []
    for o in idx.resources:
        if o.get("resourceType") != "Observation" or id(o) in seen:
            continue
        if VITAL_CATEGORY in _codes(o.get("category")):
            seen.add(id(o))
            vitals += _vital_rows(o, notes)
        elif _is_lab_observation(o):
            labs += _observation_rows(o, idx, seen, notes)
        else:
            skipped_other += 1  # social history, surveys...: not lab results or vitals

    meds: list[Medication] = []
    for m in idx.resources:
        if m.get("resourceType") in ("MedicationRequest", "MedicationStatement"):
            if m.get("status") in SKIP_STATUS:
                notes["skipped_entered_in_error"] += 1
                continue
            meds.append(_medication(m, idx))

    allergies: list[Allergy] = []
    conditions: list[Condition] = []
    refuted = 0
    for r in idx.resources:
        rt = r.get("resourceType")
        if rt not in ("AllergyIntolerance", "Condition"):
            continue
        if _status(r.get("verificationStatus")) in SKIP_VERIFICATION:
            refuted += 1
            continue
        if rt == "AllergyIntolerance":
            allergies.append(_allergy(r))
        else:
            conditions.append(_condition(r))

    if not labs and not meds and not reports and not vitals and not allergies and not conditions:
        raise ServiceError("empty_document", "The FHIR data has no lab results, medications, vitals, allergies or "
                                             "conditions to read.")

    result = ExtractionResult(source_kind=branch, page_count=1,
                              routes=[PageRoute(page=1, branch=branch, reason=reason)],  # type: ignore[arg-type]
                              provider="none")
    result.labs, result.medications, result.vitals = labs, meds, vitals
    result.allergies, result.conditions = allergies, conditions
    if labs and not meds:
        result.document_type = "laboratory_report"
    elif meds and not labs:
        result.document_type = "prescription"
    elif not labs and not meds:
        result.document_type = "radiology_report" if dr_codes & RAD_DR_CATEGORIES else \
            "laboratory_report" if dr_codes & LAB_DR_CATEGORIES else "other"
    if allergies or conditions:
        result.document_type = "other"  # a patient summary, not one lab report or prescription
    result.language = _language([x for lab in labs for x in (lab.test_name,) if x] +
                                [m.name for m in meds if m.name] +
                                [x.substance for x in allergies if x.substance] +
                                [x.name for x in conditions if x.name])  # type: ignore[assignment]
    first = reports[0] if reports else next((o for o in idx.resources if o.get("resourceType") == "Observation"
                                             and id(o) in seen and _is_lab_observation(o)), None)
    if first is not None:
        result.report_date_original = _date(first, "effectiveDateTime", "effectivePeriod", "issued")
        result.organization = _organization(first, idx)
    elif meds:
        mr = next(m for m in idx.resources if m.get("resourceType") in ("MedicationRequest", "MedicationStatement"))
        result.report_date_original = _date(mr, "authoredOn", "effectiveDateTime", "dateAsserted")
    elif vitals:  # vital signs only (e.g. one day of a connected hospital record): the date they were taken
        vo = next(o for o in idx.resources if o.get("resourceType") == "Observation" and id(o) in seen
                  and VITAL_CATEGORY in _codes(o.get("category")))
        result.report_date_original = _date(vo, "effectiveDateTime", "effectivePeriod", "issued")
    else:  # e.g. a patient summary: the date of its Composition
        comp = next((r for r in idx.resources if r.get("resourceType") == "Composition"), None)
        if comp is not None:
            result.report_date_original = _date(comp, "date")
    if notes["not_final"]:
        result.review_reasons.append("fhir_result_not_final")
    if notes["value_type_not_read"]:
        result.review_reasons.append("fhir_value_type_not_read")
    if notes["skipped_entered_in_error"]:
        result.warnings.append(f"fhir_skipped: {notes['skipped_entered_in_error']} resource(s) marked "
                               "entered-in-error or cancelled")
    if refuted:
        result.warnings.append(f"fhir_skipped: {refuted} allergy or condition record(s) marked entered-in-error "
                               "or refuted")
    if skipped_other:
        result.warnings.append(f"fhir_skipped: {skipped_other} Observation(s) that are not lab results or vitals "
                               "(e.g. social history)")
    return result
