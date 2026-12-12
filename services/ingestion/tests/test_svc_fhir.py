"""FHIR JSON input: read without a model, same public JSON. All data here is made up (synthetic)."""

from __future__ import annotations

import json

import pytest
from app.errors import ServiceError
from app.main import create_app
from app.services.fhir_reader import looks_like_fhir, read_fhir
from fastapi.testclient import TestClient
from svc_helpers import KEY, make_settings, upload

LAB = "http://terminology.hl7.org/CodeSystem/observation-category"


def obs(oid: str, name: str, value: dict | None = None, *, category: str = "laboratory", **extra) -> dict:
    o = {"resourceType": "Observation", "id": oid, "status": "final",
         "category": [{"coding": [{"system": LAB, "code": category}]}],
         "code": {"coding": [{"system": "http://loinc.org", "code": "0000-0", "display": name}]}}
    if value is not None:
        o["valueQuantity"] = value
    o.update(extra)
    return o


def bundle(*resources: dict, type_: str = "collection") -> dict:
    return {"resourceType": "Bundle", "type": type_,
            "entry": [{"fullUrl": f"urn:uuid:{r['resourceType'].lower()}-{r.get('id', i)}", "resource": r}
                      for i, r in enumerate(resources)]}


def raw(doc: object) -> bytes:
    """Write decimals exactly as given (json.dumps would turn the string '5.10' into a quoted string)."""
    return json.dumps(doc).replace('"__NUM__', "").replace('__NUM__"', "").encode()


def num(s: str) -> str:
    return f"__NUM__{s}__NUM__"


ORG = {"resourceType": "Organization", "id": "org1", "name": "Fictional Lab (synthetic)"}
PATIENT = {"resourceType": "Patient", "id": "p1", "name": [{"family": "Synthetic", "given": ["Test"]}]}
HB = obs("hb", "Hemoglobin", {"value": num("13.50"), "unit": "g/dL"},
         referenceRange=[{"low": {"value": num("13.0")}, "high": {"value": num("17.0")}}])
WBC = obs("wbc", "WBC", {"value": num("13.8"), "unit": "10*9/L"},
          interpretation=[{"coding": [{"code": "H"}]}], referenceRange=[{"text": "4.0 - 11.0"}])
CRP = obs("crp", "CRP", {"value": num("0.5"), "comparator": "<", "unit": "mg/L"})
DR = {"resourceType": "DiagnosticReport", "id": "dr1", "status": "final",
      "category": [{"coding": [{"code": "LAB"}]}], "code": {"text": "CBC"},
      "effectiveDateTime": "2026-03-04T08:15:00+03:00", "performer": [{"reference": "Organization/org1"}],
      "result": [{"reference": "Observation/hb"}, {"reference": "urn:uuid:observation-wbc"}]}
MED = {"resourceType": "MedicationRequest", "id": "m1", "status": "active", "intent": "order",
       "medicationCodeableConcept": {"text": "Amoxicillin 500 mg capsule"}, "authoredOn": "2026-03-05",
       "dosageInstruction": [{"text": "1 capsule three times a day after food",
                              "route": {"coding": [{"display": "Oral"}]},
                              "timing": {"repeat": {"frequency": num("3"), "period": num("1"), "periodUnit": "d",
                                                    "boundsDuration": {"value": num("7"), "unit": "days"}}},
                              "doseAndRate": [{"doseQuantity": {"value": num("1"), "unit": "capsule"}}]}]}


@pytest.fixture
def fclient(fixtures_dir) -> TestClient:
    return TestClient(create_app(make_settings(fixtures_dir)))


def test_lab_bundle_upload(fclient):
    data = raw(bundle(PATIENT, ORG, DR, HB, WBC, CRP))
    body = upload(fclient, data, "labs.json", document_id="d1").json()
    assert body["status"] == "success" and body["extraction_method"] == "fhir_structured"
    assert body["routes"] == [{"page": 1, "branch": "fhir", "reason": "fhir_json"}]
    assert body["document_type"] == "laboratory_report" and body["organization"] == "Fictional Lab (synthetic)"
    assert body["report_date"] == "2026-03-04" and body["language"] == "en"
    # report results first (in report order), then the other lab observations; decimals kept as written
    assert [(x["test_name"], x["value"], x["unit"], x["reference_range"], x["flag"]) for x in body["labs"]] == [
        ("Hemoglobin", "13.50", "g/dL", "13.0 - 17.0", None),
        ("WBC", "13.8", "10*9/L", "4.0 - 11.0", "H"),
        ("CRP", "<0.5", "mg/L", None, None)]
    # no model was used: no mock flags, nothing to review
    assert body["needs_review"] is False and body["review_reasons"] == [] and body["warnings"] == []
    assert body["raw_text"] is None
    assert "Synthetic" not in json.dumps(body)  # the patient's details are never copied


def test_medication_request(fclient):
    body = upload(fclient, raw(bundle(MED)), "meds.json").json()
    assert body["document_type"] == "prescription" and body["report_date"] == "2026-03-05"
    m = body["medications"][0]
    assert m == {"name": "Amoxicillin 500 mg capsule", "dosage": "1 capsule", "route": "Oral",
                 "frequency": "3 times a day", "duration": "7 days",
                 "instructions": "1 capsule three times a day after food", "page": 1}
    assert body["needs_review"] is False


def test_v1_profile_and_headers(fclient):
    r = fclient.post("/api/v1/ai/ingest-upload?profile=v1", files={"file": ("x.json", raw(bundle(DR, HB, WBC)))},
                     headers={"X-Internal-API-Key": KEY})
    body = r.json()
    assert body["extraction_method"] == "fhir_structured" and "routes" not in body
    assert body["labs"][0] == {"test_name": "Hemoglobin", "value": "13.50", "unit": "g/dL",
                               "reference_range": "13.0 - 17.0"}
    assert r.headers["X-Needs-Review"] == "false"


def test_ingest_fhir_endpoint(fclient):
    h = {"X-Internal-API-Key": KEY, "Content-Type": "application/fhir+json"}
    r = fclient.post("/api/v1/ai/ingest-fhir?document_id=d9", content=raw(bundle(DR, HB, WBC, ORG)), headers=h)
    assert r.status_code == 200 and r.json()["document_id"] == "d9"
    assert [x["test_name"] for x in r.json()["labs"]] == ["Hemoglobin", "WBC"]
    # wrong content type, non-FHIR body, no key
    r = fclient.post("/api/v1/ai/ingest-fhir", content=b"{}", headers={**h, "Content-Type": "text/plain"})
    assert r.status_code == 415
    r = fclient.post("/api/v1/ai/ingest-fhir", content=b'{"a": 1}', headers=h)
    assert r.status_code == 415 and r.json()["error_code"] == "unsupported_file_type"
    r = fclient.post("/api/v1/ai/ingest-fhir", content=raw(HB), headers={"Content-Type": "application/fhir+json"})
    assert r.status_code == 401
    r = fclient.post("/api/v1/ai/ingest-fhir", content=b"", headers=h)
    assert r.status_code == 400 and r.json()["error_code"] == "empty_file"


def test_single_resource_and_ndjson(fclient):
    body = upload(fclient, raw(HB), "hb.json").json()
    assert [x["value"] for x in body["labs"]] == ["13.50"]
    nd = b"\n".join(raw(x) for x in (HB, CRP, MED)) + b"\n"
    body = upload(fclient, nd, "export.ndjson").json()
    assert [x["test_name"] for x in body["labs"]] == ["Hemoglobin", "CRP"] and len(body["medications"]) == 1
    assert body["document_type"] == "other"  # labs and medications together


def test_panel_components_and_skips():
    panel = obs("panel", "Lipid panel", hasMember=[{"reference": "Observation/ldl"}])
    ldl = obs("ldl", "LDL", {"value": num("3.1"), "unit": "mmol/L"})
    bp = obs("bp", "Blood pressure", category="vital-signs",
             component=[{"code": {"text": "Systolic"}, "valueQuantity": {"value": num("120")}}])
    bad = obs("bad", "Old result", {"value": num("1")}, status="entered-in-error")
    prelim = obs("pre", "Potassium", {"value": num("4.1"), "unit": "mmol/L"}, status="preliminary")
    comp = obs("ua", "Urinalysis", component=[{"code": {"text": "pH"}, "valueQuantity": {"value": num("6.0")}},
                                              {"code": {"text": "Glucose"}, "valueString": "Negative"}])
    r = read_fhir(raw(bundle(panel, ldl, bp, bad, prelim, comp)), max_resources=100)
    assert [(x.test_name, x.value) for x in r.labs] == [
        ("LDL", "3.1"), ("Potassium", "4.1"), ("pH", "6.0"), ("Glucose", "Negative")]
    assert r.review_reasons == ["fhir_result_not_final"]
    assert any("entered-in-error" in w for w in r.warnings)
    assert [(v.name, v.value) for v in r.vitals] == [("Systolic", "120")]  # vital signs go to vitals, not labs


def test_contained_medication_and_arabic():
    med = {"resourceType": "MedicationStatement", "status": "active",
           "contained": [{"resourceType": "Medication", "id": "x", "code": {"text": "باراسيتامول ٥٠٠ ملغ"}}],
           "medicationReference": {"reference": "#x"},
           "dosage": [{"timing": {"repeat": {"frequency": num("1"), "period": num("8"), "periodUnit": "h"}},
                       "asNeededBoolean": True}]}
    r = read_fhir(raw(med), max_resources=10)
    assert r.medications[0].name == "باراسيتامول ٥٠٠ ملغ" and r.language == "ar"
    assert r.medications[0].frequency == "once every 8 hours" and r.medications[0].instructions == "as needed"


@pytest.mark.parametrize("data,code", [
    (b'{"resourceType": "Patient", "id": "p"}', "empty_document"),
    (b'{"resourceType": "Observation", ', "corrupt_file"),
    (b'{"resourceType": "Observation", "valueQuantity": {"value": NaN}}', "corrupt_file"),
    (b"[1, 2]", "unsupported_file_type"),
])
def test_bad_fhir_fails_closed(data, code):
    with pytest.raises(ServiceError) as e:
        read_fhir(data, max_resources=10)
    assert e.value.error_code == code


def test_limits_and_errors_over_http(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, max_fhir_resources=3)))
    r = upload(c, raw(bundle(HB, WBC, CRP)), "big.json")  # Bundle + 3 = 4 resources
    assert r.status_code == 413 and r.json()["error_code"] == "too_many_resources"
    r = upload(c, b'<Bundle xmlns="http://hl7.org/fhir"><type value="collection"/></Bundle>', "x.xml")
    assert r.status_code == 415 and "FHIR XML" in r.json()["message"]
    r = upload(c, b'{"hello": "world"}', "x.json")
    assert r.status_code == 415
    r = c.post("/api/v1/ai/ingest-upload", files=[("files", ("a.json", raw(HB))), ("files", ("b.json", raw(CRP)))],
               headers={"X-Internal-API-Key": KEY})
    assert r.status_code == 415 and r.json()["error_code"] == "unsupported_combination"
    deep = b'{"resourceType": "Bundle", "x": ' + b"[" * 100000 + b"]" * 100000 + b"}"
    r = upload(c, deep, "deep.json")
    assert r.status_code == 422 and r.json()["error_code"] == "corrupt_file"


def test_sniff():
    assert looks_like_fhir(b'\xef\xbb\xbf  {"resourceType":"Bundle"}') == "fhir"
    assert looks_like_fhir(b'<?xml version="1.0"?><Bundle xmlns="http://hl7.org/fhir">') == "fhir_xml"
    assert looks_like_fhir(b'{"a": 1}') is None
