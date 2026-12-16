"""Merging rules (docs/DESIGN_layer1_record.md). All data is made up."""

from __future__ import annotations

import pytest
from rec_helpers import H, build, doc, lab, rec_client
from record.build import build_record, medication_key
from record.errors import ServiceError
from record.schemas import BuildRecordRequest


def test_same_test_across_labs_and_languages():
    r = build(doc("a", "2026-01-10", [lab("Hb", "12.9", "g/dL", "13.0 - 17.0", "L")]),
              doc("b", "2026-03-04", [lab("الهيموجلوبين", "١٣٫٥", "g/dL")], organization="Other Lab (synthetic)"),
              doc("c", "2026-02-01", [lab("Haemoglobin", "13.10", "g/dL")]))
    (t,) = r.tests
    assert t.catalog_id == "hemoglobin" and t.name == "Hemoglobin" and t.unit == "g/dL"
    assert t.other_names == ["Haemoglobin", "Hb", "الهيموجلوبين"]
    assert [(p.date, p.value) for p in t.results] == [("2026-01-10", "12.9"), ("2026-02-01", "13.10"),
                                                       ("2026-03-04", "١٣٫٥")]  # values exactly as printed
    assert t.results[0].flag == "L" and t.results[0].reference_range == "13.0 - 17.0"  # copied, not judged
    assert t.latest.value == "١٣٫٥"
    c = t.change
    assert (c.from_value, c.to_value, c.difference, c.percent, c.days) == ("13.10", "١٣٫٥", "+0.40", "+3.1", 31)
    assert r.review_reasons == []


def test_no_change_for_qualified_or_text_values():
    r = build(doc("a", "2026-01-01", [lab("CRP", "<0.5", "mg/L")]), doc("b", "2026-02-01", [lab("CRP", "3.2", "mg/L")]),
              doc("c", "2026-01-01", [lab("Urine glucose", "Negative")]),
              doc("d", "2026-02-01", [lab("Urine glucose", "Trace")]))
    assert all(t.change is None for t in r.tests)


def test_change_down_and_from_zero():
    r = build(doc("a", "2026-01-01", [lab("WBC", "13.8", "10^9/L"), lab("Custom marker", "0", "U")]),
              doc("b", "2026-01-15", [lab("Leukocytes", "9.6", "x10^9/L"), lab("custom  MARKER", "2", "U")]))
    wbc = next(t for t in r.tests if t.catalog_id == "wbc")
    assert (wbc.change.difference, wbc.change.percent, wbc.change.days) == ("-4.2", "-30.4", 14)
    other = next(t for t in r.tests if t.catalog_id is None)
    assert other.change.difference == "+2" and other.change.percent is None  # no percent of zero


def test_duplicate_documents_merge_into_one_point():
    a = doc("upload", "2026-03-04", [lab("Hb", "13.5", "g/dL")])
    b = doc("email", "2026-03-04", [lab("Hb", "13.5", "g/dL")])
    r = build(a, b)
    (t,) = r.tests
    assert len(t.results) == 1 and t.results[0].document_ids == ["upload", "email"]
    assert [d.duplicate_of for d in r.documents] == [None, "upload"]
    assert r.review_reasons == ["duplicate_documents"]


def test_conflicting_values_same_day_kept_and_flagged():
    r = build(doc("a", "2026-03-04", [lab("Hb", "13.5", "g/dL")]), doc("b", "2026-03-04", [lab("Hb", "15.3", "g/dL")]))
    (t,) = r.tests
    assert [p.value for p in t.results] == ["13.5", "15.3"] and t.conflicting_dates == ["2026-03-04"]
    assert t.change is None and "conflicting_values" in r.review_reasons


def test_units_are_never_merged_or_converted():
    r = build(doc("a", "2026-01-01", [lab("Hb", "135", "g/L")]), doc("b", "2026-02-01", [lab("Hb", "13.6", "g/dL")]))
    assert sorted(t.unit for t in r.tests) == ["g/L", "g/dL"] and all(t.change is None for t in r.tests)
    assert "same_test_in_different_units" in r.review_reasons


def test_us_units_are_recognized_and_kept_as_printed():
    """A made-up US panel (mg/dL, mEq/L, Labcorp-style x10E3/uL): each test is found in the catalogue, nothing is
    converted, and a later Gulf result in mmol/L is its own trend, never joined to the mg/dL one (D134)."""
    us = doc("us", "2026-04-03", [lab("Glucose, Fasting", "112", "mg/dL"), lab("Cholesterol, Total", "214", "mg/dL"),
                                  lab("Potassium", "4.1", "mEq/L"), lab("WBC", "6.2", "x10E3/uL"),
                                  lab("Hemoglobin A1c", "6.1", "% of total Hgb")])
    gulf = doc("sa", "2026-06-01", [lab("Glucose, Fasting", "6.0", "mmol/L")])
    r = build(us, gulf)
    by = {(t.catalog_id, t.unit): t for t in r.tests}
    assert set(by) == {("glucose_fasting", "mg/dL"), ("glucose_fasting", "mmol/L"), ("cholesterol_total", "mg/dL"),
                       ("potassium", "mEq/L"), ("wbc", "x10E3/uL"), ("hba1c", "% of total Hgb")}
    assert by[("glucose_fasting", "mg/dL")].latest.value == "112" and by[("glucose_fasting", "mg/dL")].change is None
    assert "same_test_in_different_units" in r.review_reasons


def test_undated_and_unnamed():
    r = build(doc("a", None, [lab("Hb", "13.1", "g/dL"), lab(None, "5")]), doc("b", "2026-02-01", [lab("Hb", "13.6", "g/dL")]),
              doc("c", "15/02/2026", [lab("Hb", "13.9", "g/dL")]))  # not ISO: never guessed
    (t,) = r.tests
    assert [p.date for p in t.results] == ["2026-02-01", None, None] and t.latest.value == "13.6" and t.change is None
    assert {"undated_results", "results_without_test_name"} <= set(r.review_reasons)
    assert [d.document_id for d in r.documents] == ["b", "a", "c"]  # newest first, undated last


def test_medication_history():
    m1 = {"name": "Metformin 500 mg tablet", "dosage": "500 mg", "frequency": "1+0+1"}
    m2 = {"name": "METFORMIN 500mg", "dosage": "500 mg", "frequency": "1+0+1", "instructions": "after food"}
    m3 = {"name": "Metformin 500 mg Tablets", "dosage": "1000 mg", "frequency": "1+0+1"}
    m4 = {"name": "Metformin 850 mg", "dosage": "850 mg", "frequency": "1+0+1"}
    r = build(doc("a", "2026-01-01", meds=[m1], document_type="prescription"),
              doc("b", "2026-02-01", meds=[m2], document_type="prescription"),
              doc("c", "2026-03-01", meds=[m3, m4], document_type="prescription"))
    assert len(r.medications) == 2  # the 850 mg strength is a different medicine entry
    met = next(m for m in r.medications if m.medication_key == "metformin 500mg")
    assert met.name == "Metformin 500 mg Tablets" and met.last_seen == "2026-03-01"
    assert [(h.dosage, h.first_seen, h.last_seen, h.document_ids) for h in met.history] == [
        ("500 mg", "2026-01-01", "2026-02-01", ["a", "b"]), ("1000 mg", "2026-03-01", "2026-03-01", ["c"])]
    assert met.history[0].instructions == "after food"
    assert medication_key("باراسيتامول ٥٠٠ ملغ أقراص") == medication_key("باراسيتامول 500 ملغ")


def test_vitals_series():
    v = [{"name": "Heart rate", "value": "68", "unit": "count/min", "measured_at": "2026-03-03 08:00:00 +0300"},
         {"name": "Heart rate", "value": "75", "unit": "count/min", "measured_at": "2026-03-02T08:00:00+03:00"}]
    r = build(doc("a", None, vitals=v, document_type="other"), doc("b", None, vitals=v[:1], document_type="other"))
    (s,) = r.vitals
    assert [x.value for x in s.readings] == ["75", "68"] and s.latest.value == "68"
    assert r.review_reasons == [] and r.documents[1].duplicate_of is None  # same reading from 2 files: kept once


def test_source_review_and_v1_documents():
    v1 = {"document_id": "v1doc", "needs_review": True, "extraction": {
        "status": "success", "extraction_method": "vision_llm", "document_type": "laboratory_report",
        "organization": None, "report_date": "2026-01-01", "raw_text": None,
        "labs": [{"test_name": "HbA1c", "value": "6.1", "unit": "%", "reference_range": "4 - 5.6"}],
        "medications": []}}
    r = build(v1)
    assert r.tests[0].results[0].flag is None and r.documents[0].needs_review is True
    assert r.review_reasons == ["source_needs_review"]


def test_limits():
    with pytest.raises(ServiceError) as e:
        build(doc("a", None, [lab("Hb", "1")]), doc("a", None, [lab("Hb", "2")]))
    assert e.value.error_code == "invalid_request"


def _allergy(name, status="active", **kw) -> dict:
    return {"substance": name, "category": kw.get("category", "medication"), "criticality": kw.get("criticality"),
            "reactions": kw.get("reactions"), "clinical_status": status, "verification_status": "confirmed",
            "recorded_at": kw.get("recorded_at")}


def test_allergies_and_conditions_merged():
    old = doc("s1", "2024-05-01", document_type="other", extraction_method="fhir_structured",
              allergies=[_allergy("Penicillin", reactions="Rash"), _allergy("Latex", status="resolved")],
              conditions=[{"name": "Type 2 diabetes mellitus", "clinical_status": "active", "onset": "2019"},
                          {"name": "Appendicitis", "clinical_status": "resolved"}])
    new = doc("s2", "2026-02-10", document_type="other", extraction_method="apple_health_export",
              allergies=[_allergy("penicillin ", reactions="Hives; Wheezing", criticality="high"),
                         _allergy("فول سوداني", category="food", status=None)],
              conditions=[{"name": "Type 2 Diabetes Mellitus", "clinical_status": "active"},
                          {"name": "Hypertension", "clinical_status": "active"}])
    undated = doc("s3", None, document_type="other", allergies=[_allergy("Penicillin", reactions="Old note")])
    r = build(old, new, undated)
    # the newest document's details win; an undated one never overrides a dated one
    pen = r.allergies[0]
    assert (pen.substance, pen.reactions, pen.criticality, pen.last_seen) == ("penicillin", "Hives; Wheezing",
                                                                              "high", "2026-02-10")
    assert pen.other_names == ["Penicillin"] and pen.document_ids == ["s1", "s2", "s3"]
    # not stated as resolved first, then by name; resolved last
    assert [a.substance for a in r.allergies] == ["penicillin", "فول سوداني", "Latex"]
    assert [(c.name, c.clinical_status, c.last_seen) for c in r.conditions] == [
        ("Hypertension", "active", "2026-02-10"), ("Type 2 Diabetes Mellitus", "active", "2026-02-10"),
        ("Appendicitis", "resolved", "2024-05-01")]
    assert r.conditions[1].onset is None  # the newest document's entry, as written (no mixing of fields)
    assert [(t.document_id, t.n_allergies, t.n_conditions) for t in r.documents] == [
        ("s2", 2, 2), ("s1", 2, 2), ("s3", 1, 0)]
    assert r.review_reasons == []


def test_summary_only_duplicates_and_limits():
    a = doc("a", "2026-01-01", document_type="other", allergies=[_allergy("Penicillin")])
    b = doc("b", "2026-01-01", document_type="other", allergies=[_allergy("penicillin")])
    r = build(a, b)
    assert r.documents[1].duplicate_of == "a" and "duplicate_documents" in r.review_reasons
    assert len(r.allergies) == 1 and r.allergies[0].document_ids == ["a", "b"]
    c = doc("c", "2026-01-01", document_type="other", allergies=[_allergy("Dust", status="active")])
    assert build(a, c).documents[1].duplicate_of is None
    big = doc("x", None, allergies=[_allergy(f"A{i}") for i in range(3)])
    with pytest.raises(ServiceError) as e:
        build_record(BuildRecordRequest(documents=[big]), request_id="r", max_documents=5, max_items=2)
    assert e.value.error_code == "too_many_items"


def test_layer0_v11_response_is_accepted_as_is():
    """A real Layer 0 v1.1 answer (allergies + conditions from FHIR) goes straight in."""
    layer0 = {"status": "success", "request_id": "x", "extraction_method": "fhir_structured",
              "document_type": "other", "report_date": "2026-02-10", "pages_processed": 1, "routes": [],
              "labs": [], "medications": [], "vitals": [], "needs_review": False, "review_reasons": [], "warnings": [],
              "allergies": [{"substance": "Penicillin", "category": "medication", "criticality": "high",
                             "reactions": "Hives", "clinical_status": "active", "verification_status": "confirmed",
                             "recorded_at": "2025-11-02"}],
              "conditions": [{"name": "Asthma", "category": "problem-list-item", "clinical_status": "active",
                              "verification_status": "confirmed", "onset": "2010", "recorded_at": None}]}
    c = rec_client()
    out = c.post("/api/v1/ai/build-record", json={"documents": [{"document_id": "d1", "extraction": layer0}]},
                 headers=H).json()
    assert out["allergies"][0]["substance"] == "Penicillin" and out["allergies"][0]["criticality"] == "high"
    assert out["conditions"][0]["name"] == "Asthma" and out["documents"][0]["n_conditions"] == 1


def test_pages_are_kept_for_every_fact():
    """Feature 2 cites the page: the record keeps the document and page each fact was read from."""
    a = doc("a", "2026-01-01", labs=[{**lab("HbA1c", "7.8", "%"), "page": 2}],
            meds=[{"name": "Metformin 500 mg", "dosage": "500 mg", "frequency": "1+0+1", "page": 3}],
            allergies=[{"substance": "Penicillin", "page": 1}], conditions=[{"name": "Asthma", "page": 4}])
    b = doc("b", "2026-01-01", labs=[{**lab("HbA1c", "7.8", "%"), "page": 1}],
            meds=[{"name": "Metformin 500mg", "dosage": "500 mg", "frequency": "1+0+1"}])
    c = doc("c", "2026-03-01", labs=[lab("HbA1c", "6.9", "%")], allergies=[{"substance": "penicillin", "page": 0}])
    r = build(a, b, c)
    pts = r.tests[0].results
    assert [(p.document_id, p.page) for p in pts[0].pages] == [("a", 2), ("b", 1)]  # same day, same value: merged
    assert pts[1].pages == []  # no page known (structured file or old v1 answer)
    assert [(p.document_id, p.page) for p in r.medications[0].history[0].pages] == [("a", 3)]
    assert [(p.document_id, p.page) for p in r.allergies[0].pages] == [("a", 1)]  # page 0 is not a page
    assert [(p.document_id, p.page) for p in r.conditions[0].pages] == [("a", 4)]
