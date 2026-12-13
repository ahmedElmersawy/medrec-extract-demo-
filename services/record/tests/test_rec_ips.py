"""Patient summary export (FHIR document, International Patient Summary shape). All data is made up."""

from __future__ import annotations

import json

import pytest
from rec_helpers import H, build, doc, lab, rec_client
from record.ips import build_summary, dumps
from record.schemas import SummaryPatient

MED = {"name": "Metformin 500 mg", "dosage": "500 mg", "frequency": "twice a day", "route": "oral"}
ALLERGY = {"substance": "Penicillin", "category": "medication", "criticality": "high", "reactions": "Hives; Wheezing",
           "clinical_status": "active", "verification_status": "confirmed", "recorded_at": "2019-08-20"}
CONDITION = {"name": "Type 2 diabetes mellitus", "category": "problem-list-item", "clinical_status": "active",
             "verification_status": "confirmed", "onset": "2021", "recorded_at": "2021-02-03"}


def _docs() -> list[dict]:
    return [
        doc("lab1", "2026-03-02", labs=[lab("Hemoglobin", "13.50", "g/dL", "13.0 - 17.0", "L"),
                                        lab("CRP", "<0.5", "mg/L"), lab("HbA1c", "٧٫٢", "%"),
                                        lab("Urine glucose", "Negative")]),
        doc("rx1", "2026-03-02", document_type="prescription", meds=[MED]),
        doc("photo", None, labs=[lab("Ferritin", "40", "ng/mL")]),
        doc("apple", "2026-06-05", document_type="other", extraction_method="apple_health_export",
            vitals=[{"name": "Heart rate", "value": "68", "unit": "count/min",
                     "measured_at": "2026-06-04 07:55:00 +0300"},
                    {"name": "Mood", "value": "good", "unit": None, "measured_at": None}]),
        doc("ips", "2026-04-15", document_type="other", extraction_method="health_link",
            allergies=[ALLERGY], conditions=[CONDITION, {"name": "Appendicitis", "clinical_status": None,
                                                         "onset": "as a child"}]),
    ]


def _summary(docs: list[dict] | None = None, patient: SummaryPatient | None = None) -> tuple[dict, dict, str]:
    rec = build(*(docs or _docs()))
    bundle, skipped = build_summary(rec, patient)
    text = dumps(bundle)
    return json.loads(text), skipped, text


def _by_type(bundle: dict, rt: str) -> list[dict]:
    return [e["resource"] for e in bundle["entry"] if e["resource"]["resourceType"] == rt]


def test_document_bundle_shape():
    b, skipped, _ = _summary()
    assert b["resourceType"] == "Bundle" and b["type"] == "document" and b["timestamp"]
    comp = b["entry"][0]["resource"]
    assert comp["resourceType"] == "Composition" and comp["type"]["coding"][0]["code"] == "60591-5"
    assert [s["code"]["coding"][0]["code"] for s in comp["section"]] == [
        "48765-2", "11450-4", "10160-0", "30954-2", "8716-3"]
    # every reference resolves inside the bundle
    urls = {e["fullUrl"] for e in b["entry"]}
    refs = [r["reference"] for s in comp["section"] for r in s.get("entry", [])] + [comp["subject"]["reference"],
                                                                                     comp["author"][0]["reference"]]
    assert refs and set(refs) <= urls
    assert all(s["text"]["div"].startswith('<div xmlns="http://www.w3.org/1999/xhtml">') for s in comp["section"])
    assert skipped == {"undated_results": 1, "vitals_without_time": 1}
    results = next(s for s in comp["section"] if s["code"]["coding"][0]["code"] == "30954-2")
    assert "1 result(s) without a date are not included." in results["text"]["div"]


def test_values_copied_exactly():
    b, _, text = _summary()
    obs = {o["code"]["text"]: o for o in _by_type(b, "Observation")}
    assert '"value": 13.50' in text  # the printed digits, as a JSON number
    assert obs["Hemoglobin"]["valueQuantity"] == {"value": 13.50, "unit": "g/dL"}
    assert obs["Hemoglobin"]["referenceRange"] == [{"text": "13.0 - 17.0"}]
    assert obs["Hemoglobin"]["interpretation"] == [{"text": "L"}]  # copied as printed, not mapped to a judgement
    crp = obs["C-reactive protein"]  # printed "CRP": the record uses the catalog's name
    assert crp["valueQuantity"] == {"value": 0.5, "comparator": "<", "unit": "mg/L"}
    assert obs["HbA1c"]["valueQuantity"]["value"] == 7.2  # Arabic-Indic digits written as ASCII
    assert obs["Urine glucose"]["valueString"] == "Negative"
    assert "Ferritin" not in obs  # undated: left out, counted
    hr = obs["Heart rate"]
    assert hr["effectiveDateTime"] == "2026-06-04T07:55:00+03:00"
    assert hr["code"]["coding"][0] == {"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}


def test_allergies_conditions_and_medicines():
    b, _, _ = _summary()
    (a,) = _by_type(b, "AllergyIntolerance")
    assert a["code"] == {"text": "Penicillin"} and a["criticality"] == "high" and a["category"] == ["medication"]
    assert a["clinicalStatus"]["coding"][0]["code"] == "active" and a["recordedDate"] == "2019-08-20"
    assert [m["text"] for m in a["reaction"][0]["manifestation"]] == ["Hives", "Wheezing"]
    conds = {c["code"]["text"]: c for c in _by_type(b, "Condition")}
    assert conds["Type 2 diabetes mellitus"]["onsetDateTime"] == "2021"
    # unknown status: marked absent, never guessed; free-text onset kept as text
    assert conds["Appendicitis"]["clinicalStatus"]["extension"][0]["valueCode"] == "unknown"
    assert conds["Appendicitis"]["onsetString"] == "as a child"
    (m,) = _by_type(b, "MedicationStatement")
    assert m["status"] == "unknown" and m["medicationCodeableConcept"] == {"text": "Metformin 500 mg"}
    assert m["effectivePeriod"] == {"start": "2026-03-02", "end": "2026-03-02"}
    assert m["dosage"] == [{"text": "500 mg, twice a day, oral"}]


def test_patient_details_only_when_sent():
    b, _, _ = _summary()
    (p,) = _by_type(b, "Patient")
    assert p["name"][0]["extension"][0]["valueCode"] == "masked" and "_birthDate" in p
    b, _, _ = _summary(patient=SummaryPatient(name="Test Patient (synthetic)", birth_date="1980-01-31",
                                              gender="female"))
    (p,) = _by_type(b, "Patient")
    assert p["name"] == [{"text": "Test Patient (synthetic)"}] and p["birthDate"] == "1980-01-31"


def test_empty_required_sections_say_unavailable():
    b, _, _ = _summary([doc("lab1", "2026-03-02", labs=[lab("Hemoglobin", "13.5", "g/dL")])])
    sec = {s["code"]["coding"][0]["code"]: s for s in b["entry"][0]["resource"]["section"]}
    for code in ("48765-2", "11450-4", "10160-0"):  # required by IPS
        assert sec[code]["emptyReason"]["coding"][0]["code"] == "unavailable" and "entry" not in sec[code]
    assert "8716-3" not in sec  # optional and empty: left out


def test_round_trip_through_layer0_reader():
    """The ingestion service's own FHIR reader reads the export back with the same facts."""
    fhir_reader = pytest.importorskip("app.services.fhir_reader")
    _, _, text = _summary()
    r = fhir_reader.read_fhir(text.encode(), max_resources=1000)
    assert [x.substance for x in r.allergies] == ["Penicillin"]
    assert [x.name for x in r.conditions] == ["Appendicitis", "Type 2 diabetes mellitus"]
    assert {(x.test_name, x.value) for x in r.labs} == {
        ("Hemoglobin", "13.50"), ("C-reactive protein", "<0.5"), ("HbA1c", "7.2"), ("Urine glucose", "Negative")}
    assert [m.name for m in r.medications] == ["Metformin 500 mg"]
    assert [(v.name, v.value) for v in r.vitals] == [("Heart rate", "68")]


def test_endpoint():
    c = rec_client()
    r = c.post("/api/v1/ai/patient-summary", json={"documents": _docs()}, headers=H)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/fhir+json")
    assert r.headers["cache-control"] == "no-store"
    assert r.headers["x-summary-skipped"] == "undated_results=1,vitals_without_time=1"
    assert r.json()["type"] == "document"
    assert c.post("/api/v1/ai/patient-summary", json={"documents": _docs()}).status_code == 401
    bad = c.post("/api/v1/ai/patient-summary", json={"documents": _docs(), "patient": {"birth_date": "31/01/1980"}},
                 headers=H)
    assert bad.status_code == 422 and "31/01/1980" not in bad.text
