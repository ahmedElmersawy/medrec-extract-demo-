"""The Layer 1 record -> one FHIR R4 document Bundle shaped as an International Patient Summary (IPS).

Code only, no model. Every value is copied as the record holds it: numbers keep their digits ("13.50" stays
13.50 in the JSON), nothing is converted or judged, a printed flag is copied as text. What the record does not
know is marked with the standard data-absent-reason extension, never filled in.

Sections: allergies, problems (conditions), medicines, results (labs), vital signs. The first three are required
by IPS; when the record has none they carry emptyReason "unavailable" (not "no allergies": the documents simply
did not say). Undated lab results are left out (IPS needs a date) and counted in the section text.

Checked with the official HL7 FHIR validator against IPS 2.0.0 (tools/validate_ips.py, a CI job). One exception to
"nothing filled in": an allergy listed without a status is exported as active and unconfirmed, with a note (D126).
"""

from __future__ import annotations

import html
import json
import re
import uuid
from datetime import UTC, datetime
from typing import Any

from medrec.parsing import normalize_digits
from record.schemas import RecordResponse, SummaryPatient

LOINC = "http://loinc.org"
DAR = "http://hl7.org/fhir/StructureDefinition/data-absent-reason"
ALLERGY_CLINICAL = "http://terminology.hl7.org/CodeSystem/allergyintolerance-clinical"
ALLERGY_VERIFICATION = "http://terminology.hl7.org/CodeSystem/allergyintolerance-verification"
CONDITION_CLINICAL = "http://terminology.hl7.org/CodeSystem/condition-clinical"
CONDITION_VERIFICATION = "http://terminology.hl7.org/CodeSystem/condition-ver-status"
CONDITION_CATEGORY = "http://terminology.hl7.org/CodeSystem/condition-category"
OBS_CATEGORY = "http://terminology.hl7.org/CodeSystem/observation-category"
EMPTY_REASON = "http://terminology.hl7.org/CodeSystem/list-empty-reason"

ALLERGY_CLINICAL_CODES = {"active", "inactive", "resolved"}
ALLERGY_VERIFICATION_CODES = {"unconfirmed", "presumed", "confirmed", "refuted", "entered-in-error"}
ALLERGY_CATEGORIES = {"food", "medication", "environment", "biologic"}
CRITICALITY = {"low", "high", "unable-to-assess"}
CONDITION_CLINICAL_CODES = {"active", "recurrence", "relapse", "inactive", "remission", "resolved"}
CONDITION_VERIFICATION_CODES = {"unconfirmed", "provisional", "differential", "confirmed", "refuted",
                                "entered-in-error"}
CONDITION_CATEGORIES = {"problem-list-item", "encounter-diagnosis"}

# LOINC codes for the vitals Apple Health and FHIR files name this way (matched on the lower-cased name). Some
# need a second code the FHIR vital-sign profiles require (resting heart rate is also a heart rate).
VITAL_LOINC: dict[str, list[tuple[str, str]]] = {
    "heart rate": [("8867-4", "Heart rate")],
    "resting heart rate": [("40443-4", "Heart rate --resting"), ("8867-4", "Heart rate")],
    "oxygen saturation": [("2708-6", "Oxygen saturation in Arterial blood"),
                          ("59408-5", "Oxygen saturation in Arterial blood by Pulse oximetry")],
    "body temperature": [("8310-5", "Body temperature")],
    "weight": [("29463-7", "Body weight")],
    "body weight": [("29463-7", "Body weight")],
    "height": [("8302-2", "Body height")],
    "body height": [("8302-2", "Body height")],
    "body mass index": [("39156-5", "Body mass index (BMI) [Ratio]")],
    "respiratory rate": [("9279-1", "Respiratory rate")],
}
# Blood pressure: FHIR wants one panel with both numbers. A systolic and a diastolic reading taken at exactly the
# same time (as Apple Health writes them) become one panel; any other reading stays text-only, never paired by guess.
BP_PANEL = ("85354-9", "Blood pressure panel with all children optional")
BP_PARTS = {"systolic blood pressure": ("8480-6", "Systolic blood pressure"),
            "diastolic blood pressure": ("8462-4", "Diastolic blood pressure")}

# Units as Apple Health and FHIR files spell them -> the UCUM code the FHIR vital-sign profiles require. Only
# spellings of the same unit: nothing is converted. A coded vital whose unit is not here keeps its name as text
# but not its LOINC code (a LOINC vital sign without a UCUM unit is invalid FHIR).
UCUM = "http://unitsofmeasure.org"
VITAL_UCUM = {
    "count/min": "/min", "beats/min": "/min", "bpm": "/min", "/min": "/min", "breaths/min": "/min",
    "mmhg": "mm[Hg]", "mm hg": "mm[Hg]", "mm[hg]": "mm[Hg]", "%": "%",
    "degc": "Cel", "°c": "Cel", "cel": "Cel", "degf": "[degF]", "°f": "[degF]", "[degf]": "[degF]",
    "kg": "kg", "g": "g", "lb": "[lb_av]", "lbs": "[lb_av]", "[lb_av]": "[lb_av]",
    "cm": "cm", "in": "[in_i]", "[in_i]": "[in_i]",
    "kg/m2": "kg/m2", "kg/m^2": "kg/m2", "kg/m²": "kg/m2",
}

SECTIONS = {  # key -> (LOINC code, LOINC display, title shown to people)
    "allergies": ("48765-2", "Allergies and adverse reactions Document", "Allergies and intolerances"),
    "problems": ("11450-4", "Problem list - Reported", "Problem list"),
    "medications": ("10160-0", "History of Medication use Narrative", "History of medication use"),
    "results": ("30954-2", "Relevant diagnostic tests/laboratory data note", "Results"),
    "vitals": ("8716-3", "Vital signs note", "Vital signs"),
}

_FHIR_DATETIME = re.compile(r"^\d{4}(-\d{2}(-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?)?)?$")
_NUMBER = re.compile(r"^(<=|>=|<|>)?\s*(-?\d+(?:\.\d+)?)$")
_NUM_MARK = "\x00NUM:"


class _Num(str):
    """A decimal written into the JSON as a number exactly as printed (json would turn 13.50 into 13.5)."""


def _fhir_datetime(s: str | None) -> str | None:
    """A FHIR date/dateTime as written, or the Apple form '2026-03-03 08:00:00 +0300' rewritten; else None."""
    if not s:
        return None
    t = s.strip()
    m = re.match(r"^(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) ([+-]\d{2}):?(\d{2})$", t)
    if m:
        t = f"{m[1]}T{m[2]}{m[3]}:{m[4]}"
    return t if _FHIR_DATETIME.match(t) else None


def _absent(reason: str = "unknown") -> dict:
    return {"extension": [{"url": DAR, "valueCode": reason}]}


def _concept(text: str, system: str | None = None, code: str | None = None, display: str | None = None) -> dict:
    cc: dict[str, Any] = {"text": text}
    if system and code:
        cc["coding"] = [{"system": system, "code": code, **({"display": display} if display else {})}]
    return cc


def _value(value: str | None, unit: str | None, ucum: str | None = None) -> dict:
    """valueQuantity for a plain number (with < or >), else valueString as printed. `ucum`: the unit's UCUM code."""
    if value is None:
        return {"dataAbsentReason": {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/data-absent-reason",
                                                 "code": "unknown"}]}}
    m = _NUMBER.match(normalize_digits(value).strip())  # "1,5" or "12,500" stay text: never guess a separator
    if not m:
        return {"valueString": value}
    q: dict[str, Any] = {"value": _Num(m[2])}
    if m[1]:
        q["comparator"] = m[1]
    if unit:
        q["unit"] = unit
    if ucum:
        q["system"], q["code"] = UCUM, ucum
    return {"valueQuantity": q}


def _div(items: list[str]) -> dict:
    body = "".join(f"<li>{html.escape(x)}</li>" for x in items) if items else ""
    inner = f"<ul>{body}</ul>" if body else "<p>No information in the patient's documents.</p>"
    return {"status": "generated", "div": f'<div xmlns="http://www.w3.org/1999/xhtml">{inner}</div>'}


def build_summary(rec: RecordResponse, patient: SummaryPatient | None, *, now: datetime | None = None
                  ) -> tuple[dict, dict[str, int]]:
    """(the Bundle, counts of what was left out). The Bundle is plain JSON-ready data (see `dumps`)."""
    now = now or datetime.now(UTC)
    entries: list[dict] = []

    def add(resource: dict) -> str:
        url = f"urn:uuid:{uuid.uuid4()}"
        entries.append({"fullUrl": url, "resource": resource})
        return url

    # ---- patient and author ----
    pat: dict[str, Any] = {"resourceType": "Patient"}
    if patient and patient.name:
        pat["name"] = [{"text": patient.name}]
    else:
        # the patient chose not to include it (or the backend did not send it); IPS needs a name element, so the
        # text is present but marked masked
        pat["name"] = [{"_text": _absent("masked")}]
    if patient and patient.birth_date:
        pat["birthDate"] = patient.birth_date
    else:
        pat["_birthDate"] = _absent("masked")
    if patient and patient.gender:
        pat["gender"] = patient.gender
    pat_ref = {"reference": add(pat)}
    device_ref = {"reference": add({"resourceType": "Device", "deviceName": [
        {"name": "Medical records app: summary built by code from documents the patient provided",
         "type": "user-friendly-name"}]}), "display": "Medical records app"}

    skipped = {"undated_results": 0, "vitals_without_time": 0}
    sections: dict[str, tuple[list[dict], list[str]]] = {k: ([], []) for k in SECTIONS}

    # ---- allergies ----
    for a in rec.allergies:
        r: dict[str, Any] = {"resourceType": "AllergyIntolerance", "code": _concept(a.substance), "patient": pat_ref}
        verification = a.verification_status if a.verification_status in ALLERGY_VERIFICATION_CODES else None
        if a.clinical_status in ALLERGY_CLINICAL_CODES:
            r["clinicalStatus"] = {"coding": [{"system": ALLERGY_CLINICAL, "code": a.clinical_status}]}
        else:
            # FHIR requires a status on every allergy. A document that lists an allergy without one is read the
            # cautious way, as active, with a note; unconfirmed unless the document said otherwise (D126).
            r["clinicalStatus"] = {"coding": [{"system": ALLERGY_CLINICAL, "code": "active"}]}
            r["note"] = [{"text": "The document did not state whether this allergy is current; listed as active "
                                  "to be safe."}]
            verification = verification or "unconfirmed"
        if verification:
            r["verificationStatus"] = {"coding": [{"system": ALLERGY_VERIFICATION, "code": verification}]}
        cats = [c.strip() for c in (a.category or "").split(",") if c.strip() in ALLERGY_CATEGORIES]
        if cats:
            r["category"] = cats
        if a.criticality in CRITICALITY:
            r["criticality"] = a.criticality
        if _fhir_datetime(a.recorded_at):
            r["recordedDate"] = _fhir_datetime(a.recorded_at)
        if a.reactions:
            r["reaction"] = [{"manifestation": [{"text": m.strip()} for m in a.reactions.split(";") if m.strip()]}]
        sections["allergies"][0].append({"reference": add(r)})
        sections["allergies"][1].append(f"{a.substance} ({a.clinical_status or 'status not stated'})"
                                        + (f": {a.reactions}" if a.reactions else ""))

    # ---- conditions ----
    for c in rec.conditions:
        r = {"resourceType": "Condition", "code": _concept(c.name), "subject": pat_ref}
        if c.clinical_status in CONDITION_CLINICAL_CODES:  # optional in FHIR: left out when not stated
            r["clinicalStatus"] = {"coding": [{"system": CONDITION_CLINICAL, "code": c.clinical_status}]}
        if c.verification_status in CONDITION_VERIFICATION_CODES:
            r["verificationStatus"] = {"coding": [{"system": CONDITION_VERIFICATION, "code": c.verification_status}]}
        cats = [x.strip() for x in (c.category or "").split(",") if x.strip()]
        if cats:
            r["category"] = [{"coding": [{"system": CONDITION_CATEGORY, "code": x}]} if x in CONDITION_CATEGORIES
                             else {"text": x} for x in cats]
        onset = _fhir_datetime(c.onset)
        if onset:
            r["onsetDateTime"] = onset
        elif c.onset:
            r["onsetString"] = c.onset
        if _fhir_datetime(c.recorded_at):
            r["recordedDate"] = _fhir_datetime(c.recorded_at)
        sections["problems"][0].append({"reference": add(r)})
        sections["problems"][1].append(f"{c.name} ({c.clinical_status or 'status not stated'})"
                                       + (f", since {c.onset}" if c.onset else ""))

    # ---- medicines: one statement per dose history entry; the record never says a medicine is current ----
    for m in rec.medications:
        for h in m.history:
            r = {"resourceType": "MedicationStatement", "status": "unknown",
                 "medicationCodeableConcept": _concept(m.name), "subject": pat_ref}
            period = {k: v for k, v in (("start", h.first_seen), ("end", h.last_seen)) if _fhir_datetime(v)}
            if period:
                r["effectivePeriod"] = period
            else:
                r["_effectiveDateTime"] = _absent()
            dose = ", ".join(x for x in (h.dosage, h.frequency, h.route, h.duration) if x)
            dosage: dict[str, Any] = {}
            if dose:
                dosage["text"] = dose
            if h.instructions:
                dosage["patientInstruction"] = h.instructions
            if dosage:
                r["dosage"] = [dosage]
            r["note"] = [{"text": "Listed in the patient's documents; not proof it is taken now."}]
            sections["medications"][0].append({"reference": add(r)})
            sections["medications"][1].append(f"{m.name}" + (f": {dose}" if dose else "")
                                              + (f" (listed {h.first_seen} to {h.last_seen})" if h.first_seen else ""))

    # ---- lab results ----
    for t in rec.tests:
        for p in t.results:
            if not _fhir_datetime(p.date):
                skipped["undated_results"] += 1
                continue
            r = {"resourceType": "Observation", "status": "final",
                 "category": [{"coding": [{"system": OBS_CATEGORY, "code": "laboratory"}]}],
                 "code": _concept(t.name), "subject": pat_ref, "effectiveDateTime": p.date,
                 **_value(p.value, t.unit)}
            if p.reference_range:
                r["referenceRange"] = [{"text": p.reference_range}]
            if p.flag:
                r["interpretation"] = [{"text": p.flag}]  # as printed; not mapped to a code (no judgement)
            sections["results"][0].append({"reference": add(r)})
            sections["results"][1].append(f"{p.date} {t.name}: {p.value or '—'}" + (f" {t.unit}" if t.unit else ""))
    if skipped["undated_results"]:
        sections["results"][1].append(f"{skipped['undated_results']} result(s) without a date are not included.")

    # ---- vitals ----
    vital_cat = [{"coding": [{"system": OBS_CATEGORY, "code": "vital-signs"}]}]
    bp: dict[str, dict[str, tuple[str, Any, Any]]] = {}  # time -> part -> (value, unit, ucum)
    for s in rec.vitals:
        key = s.name.strip().casefold()
        ucum = VITAL_UCUM.get((s.unit or "").strip().casefold())
        for rd in s.readings:
            if key in BP_PARTS and ucum == "mm[Hg]" and _fhir_datetime(rd.measured_at) and rd.value:
                bp.setdefault(_fhir_datetime(rd.measured_at), {})[key] = (rd.value, s.unit, ucum)
    paired = {t for t, parts in bp.items() if len(parts) == 2 and all(
        "valueQuantity" in _value(v, u) for v, u, _ in parts.values())}
    for when in sorted(paired):
        parts = bp[when]
        r = {"resourceType": "Observation", "status": "final", "category": vital_cat,
             "code": _concept("Blood pressure", LOINC, *BP_PANEL), "subject": pat_ref, "effectiveDateTime": when,
             "component": [{"code": _concept(BP_PARTS[k][1], LOINC, *BP_PARTS[k]), **_value(*parts[k])}
                           for k in BP_PARTS]}
        sections["vitals"][0].append({"reference": add(r)})
        sections["vitals"][1].append(
            f"{when} Blood pressure: {parts['systolic blood pressure'][0]}/{parts['diastolic blood pressure'][0]}"
            f" {parts['systolic blood pressure'][1]}")
    for s in rec.vitals:
        key = s.name.strip().casefold()
        ucum = VITAL_UCUM.get((s.unit or "").strip().casefold())
        codes = VITAL_LOINC.get(key) if ucum else None
        for rd in s.readings:
            when = _fhir_datetime(rd.measured_at)
            if not when:
                skipped["vitals_without_time"] += 1
                continue
            if key in BP_PARTS and when in paired:
                continue
            value = _value(rd.value, s.unit, ucum)
            code = _concept(s.name)
            if codes and "valueQuantity" in value:  # a coded vital sign must carry a number with a UCUM unit
                code["coding"] = [{"system": LOINC, "code": c, "display": d} for c, d in codes]
            r = {"resourceType": "Observation", "status": "final", "category": vital_cat, "code": code,
                 "subject": pat_ref, "effectiveDateTime": when, **value}
            sections["vitals"][0].append({"reference": add(r)})
            sections["vitals"][1].append(f"{when} {s.name}: {rd.value or '—'}" + (f" {s.unit}" if s.unit else ""))

    # ---- the composition (first entry) ----
    comp_sections = []
    for key, (code, display, title) in SECTIONS.items():
        refs, lines = sections[key]
        if not refs and key in ("results", "vitals"):
            continue  # optional in IPS: left out when empty
        sec: dict[str, Any] = {"title": title, "code": _concept(title, LOINC, code, display), "text": _div(lines)}
        if refs:
            sec["entry"] = refs
        else:
            sec["emptyReason"] = {"coding": [{"system": EMPTY_REASON, "code": "unavailable",
                                              "display": "Unavailable"}]}
        comp_sections.append(sec)
    stamp = now.isoformat(timespec="seconds")
    composition = {"resourceType": "Composition", "status": "final",
                   "type": _concept("Patient summary Document", LOINC, "60591-5", "Patient summary Document"),
                   "subject": pat_ref, "date": stamp, "author": [device_ref],
                   "title": "Patient summary (from documents the patient provided)", "section": comp_sections}
    comp_url = f"urn:uuid:{uuid.uuid4()}"
    bundle = {"resourceType": "Bundle",
              "identifier": {"system": "urn:ietf:rfc:3986", "value": f"urn:uuid:{uuid.uuid4()}"},
              "type": "document", "timestamp": stamp,
              "entry": [{"fullUrl": comp_url, "resource": composition}, *entries]}
    return bundle, skipped


def dumps(bundle: dict) -> str:
    """JSON text with decimals written exactly as printed."""
    def mark(o: Any) -> Any:
        if isinstance(o, _Num):
            return f"{_NUM_MARK}{o}\x00"
        if isinstance(o, dict):
            return {k: mark(v) for k, v in o.items()}
        if isinstance(o, list):
            return [mark(v) for v in o]
        return o
    text = json.dumps(mark(bundle), ensure_ascii=False, indent=1)
    return re.sub(r'"\\u0000NUM:(-?\d+(?:\.\d+)?)\\u0000"', r"\1", text)
