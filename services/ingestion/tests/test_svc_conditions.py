"""Conditions (diagnoses) read by the model from a document's pages (v1.1). The model's answer is a mock fixture;
every document is fictional."""

from __future__ import annotations

import svc_docs as d
from app.services.extractor import _check_conditions
from app.services.llm.prompt import SYSTEM_PROMPT, extraction_schema
from app.services.result import Condition, ExtractionResult, PageRoute
from svc_helpers import KEY, add_fixture, upload

DISCHARGE_TEXT = ("Fictional Hospital (synthetic)\nDischarge summary 2026-03-04\n"
                  "Past history: Type 2 diabetes since 2015\nDiagnosis: community-acquired pneumonia\n"
                  "Family history: father had a stroke\n")


def _ext(conditions: list[dict], doc_type: str = "discharge_summary") -> dict:
    return {"document_type": doc_type, "language": "en", "organization": "Fictional Hospital (synthetic)",
            "report_date_original": "2026-03-04", "handwriting_present": False, "labs": [], "medications": [],
            "allergies": [], "conditions": conditions}


def test_text_page_condition_kept_and_invented_one_dropped(client, fixtures_dir):
    data = d.pdf([DISCHARGE_TEXT])
    add_fixture(fixtures_dir, data, _ext([
        {"name": "Type 2 diabetes", "onset": "since 2015", "page": 1},
        {"name": "community-acquired pneumonia", "onset": None, "page": 1},
        {"name": "Hypertension", "onset": None, "page": 1}]))  # not on the page
    body = upload(client, data, "discharge.pdf").json()
    assert [(c["name"], c["onset"], c["page"]) for c in body["conditions"]] == [
        ("Type 2 diabetes", "since 2015", 1), ("community-acquired pneumonia", None, 1)]
    c = body["conditions"][0]
    assert c["clinical_status"] is None and c["verification_status"] is None and c["category"] is None
    assert any(w.startswith("conditions_dropped: 1 ") for w in body["warnings"])
    assert body["needs_review"] is True and "conditions_read_by_model" in body["review_reasons"]
    assert "allergies_read_by_model" not in body["review_reasons"]


def test_scanned_page_condition_is_kept_and_flagged(client, fixtures_dir):
    data = d.pdf([None])  # an image-only page: the text check cannot apply
    add_fixture(fixtures_dir, data, _ext([{"name": "Asthma", "onset": None, "page": 1}]))
    body = upload(client, data, "scan.pdf").json()
    assert [c["name"] for c in body["conditions"]] == ["Asthma"]
    assert "conditions_read_by_model" in body["review_reasons"]


def test_no_conditions_no_flag(client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT])
    add_fixture(fixtures_dir, data, _ext([], "laboratory_report") | {
        "labs": [{"test_name": "Hemoglobin", "value": "13.5", "unit": "g/dL", "reference_range": "13.0 - 17.0",
                  "flag": None, "page": 1}]})
    body = upload(client, data, "lab.pdf").json()
    assert body["conditions"] == [] and "conditions_read_by_model" not in body["review_reasons"]


def test_v1_profile_unchanged(client, fixtures_dir):
    data = d.pdf([DISCHARGE_TEXT])
    add_fixture(fixtures_dir, data, _ext([{"name": "Type 2 diabetes", "onset": None, "page": 1}]))
    r = client.post("/api/v1/ai/ingest-upload?profile=v1", files={"file": ("x.pdf", data)},
                    headers={"X-Internal-API-Key": KEY})
    assert r.status_code == 200 and "conditions" not in r.json()
    assert "conditions_read_by_model" not in r.headers["X-Review-Reasons"]  # the v1 model is not asked


def test_schema_and_prompt():
    assert "conditions" in extraction_schema("v1.1")["properties"]
    assert "conditions" in extraction_schema("v1.1")["required"]  # strict: the model always answers the field
    assert "conditions" not in extraction_schema("v1")["properties"]
    assert "rule out" in SYSTEM_PROMPT and "family history" in SYSTEM_PROMPT
    assert "Never infer a condition from a medicine or a result" in SYSTEM_PROMPT


def test_text_check_arabic_and_blank():
    r = ExtractionResult(source_kind="pdf", page_count=1, routes=[PageRoute(1, "pdf_text", "text_layer_ok")])
    r.conditions = [Condition("السكري", None, None, None, None, None, page=1),
                    Condition("  ", None, None, None, None, None, page=1),
                    Condition("Migraine", None, None, None, None, None, page=2)]  # page 2 is a scan
    _check_conditions(r, {1: "التشخيص: سكري من النوع الثاني"})
    assert [c.name for c in r.conditions] == ["السكري", "Migraine"]  # "ال" and spelling-insensitive
    assert r.review_reasons == ["conditions_read_by_model"] and r.warnings[0].startswith("conditions_dropped: 1 ")
