"""Helpers shared by record tests. All documents are made up."""

from __future__ import annotations

from fastapi.testclient import TestClient

from record.build import build_record
from record.config import Settings
from record.main import create_app
from record.schemas import BuildRecordRequest, RecordResponse

KEY = "test-internal-key"
H = {"X-Internal-API-Key": KEY}


def rec_client(**kw) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, internal_api_key=KEY, **kw)))


def lab(name, value, unit=None, rng=None, flag=None) -> dict:
    return {"test_name": name, "value": value, "unit": unit, "reference_range": rng, "flag": flag}


def doc(doc_id: str, date: str | None, labs=(), meds=(), vitals=(), **extra) -> dict:
    return {"document_id": doc_id, "extraction": {
        "status": "success", "extraction_method": "pdf_text_llm", "document_type": extra.pop("document_type",
                                                                                            "laboratory_report"),
        "organization": extra.pop("organization", "Fictional Lab (synthetic)"), "report_date": date,
        "labs": list(labs), "medications": list(meds), "vitals": list(vitals), **extra}}


def build(*docs: dict) -> RecordResponse:
    return build_record(BuildRecordRequest(documents=list(docs)), request_id="r1", max_documents=500,
                        max_items=50000)
