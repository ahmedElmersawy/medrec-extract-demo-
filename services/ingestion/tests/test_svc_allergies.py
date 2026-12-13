"""Allergies read by the model from a document's pages (v1.1). The model's answer is a mock fixture; every
document is fictional."""

from __future__ import annotations

import svc_docs as d
from app.services.extractor import _check_allergies
from app.services.llm.prompt import SYSTEM_PROMPT, extraction_schema
from app.services.result import Allergy, ExtractionResult, PageRoute
from svc_helpers import KEY, add_fixture, upload

DISCHARGE_TEXT = ("Fictional Hospital (synthetic)\nDischarge summary 2026-03-04\n"
                  "Allergies: Penicillin (rash)\nDiagnosis: community-acquired pneumonia\n")


def _ext(allergies: list[dict], doc_type: str = "discharge_summary") -> dict:
    return {"document_type": doc_type, "language": "en", "organization": "Fictional Hospital (synthetic)",
            "report_date_original": "2026-03-04", "handwriting_present": False, "labs": [], "medications": [],
            "allergies": allergies}


def test_text_page_allergy_kept_and_invented_one_dropped(client, fixtures_dir):
    data = d.pdf([DISCHARGE_TEXT])
    add_fixture(fixtures_dir, data, _ext([{"substance": "Penicillin", "reactions": "rash", "page": 1},
                                          {"substance": "Sulfa drugs", "reactions": None, "page": 1}]))
    body = upload(client, data, "discharge.pdf").json()
    assert [(a["substance"], a["reactions"], a["page"]) for a in body["allergies"]] == [("Penicillin", "rash", 1)]
    a = body["allergies"][0]
    assert a["clinical_status"] is None and a["criticality"] is None  # not printed: never filled in
    assert any(w.startswith("allergies_dropped: 1 ") for w in body["warnings"])  # not on the page: removed
    assert body["needs_review"] is True and "allergies_read_by_model" in body["review_reasons"]


def test_scanned_page_allergy_is_kept_and_flagged(client, fixtures_dir):
    data = d.pdf([None])  # an image-only page: the text check cannot apply
    add_fixture(fixtures_dir, data, _ext([{"substance": "Aspirin", "reactions": "wheezing", "page": 1}]))
    body = upload(client, data, "scan.pdf").json()
    assert [a["substance"] for a in body["allergies"]] == ["Aspirin"]
    assert "allergies_read_by_model" in body["review_reasons"]


def test_no_allergies_no_flag(client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT])
    add_fixture(fixtures_dir, data, _ext([], "laboratory_report") | {
        "labs": [{"test_name": "Hemoglobin", "value": "13.5", "unit": "g/dL", "reference_range": "13.0 - 17.0",
                  "flag": None, "page": 1}]})
    body = upload(client, data, "lab.pdf").json()
    assert body["allergies"] == [] and "allergies_read_by_model" not in body["review_reasons"]


def test_v1_profile_unchanged(client, fixtures_dir):
    data = d.pdf([DISCHARGE_TEXT])
    add_fixture(fixtures_dir, data, _ext([{"substance": "Penicillin", "reactions": "rash", "page": 1}]))
    r = client.post("/api/v1/ai/ingest-upload?profile=v1", files={"file": ("x.pdf", data)},
                    headers={"X-Internal-API-Key": KEY})
    assert r.status_code == 200 and "allergies" not in r.json()
    assert "allergies_read_by_model" not in r.headers["X-Review-Reasons"]  # the v1 model is not asked


def test_schema_and_prompt():
    assert "allergies" in extraction_schema("v1.1")["properties"]
    assert "allergies" in extraction_schema("v1.1")["required"]  # strict: the model always answers the field
    assert "allergies" not in extraction_schema("v1")["properties"]
    assert "NKDA" in SYSTEM_PROMPT and "relative's allergy" in SYSTEM_PROMPT


def test_text_check_arabic_and_blank():
    r = ExtractionResult(source_kind="pdf", page_count=1, routes=[PageRoute(1, "pdf_text", "text_layer_ok")])
    r.allergies = [Allergy("البنسلين", None, None, "طفح", None, None, None, page=1),
                   Allergy("  ", None, None, None, None, None, None, page=1),
                   Allergy("Ibuprofen", None, None, None, None, None, None, page=2)]  # page 2 is a scan
    _check_allergies(r, {1: "الحساسية: بنسلين (طفح جلدي)"})
    assert [a.substance for a in r.allergies] == ["البنسلين", "Ibuprofen"]  # "ال" and spelling-insensitive
    assert r.review_reasons == ["allergies_read_by_model"] and r.warnings[0].startswith("allergies_dropped: 1 ")
