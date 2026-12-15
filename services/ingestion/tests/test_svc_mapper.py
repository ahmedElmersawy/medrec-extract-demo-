"""Mapper + public-contract snapshots. Changing app/schemas.py (or the mapper) should break ONLY
this file. Regenerate deliberately with: UPDATE_SNAPSHOTS=1 uv run pytest services/ingestion/tests/test_svc_mapper.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from app.mapper import extraction_method, to_public
from app.schemas import ErrorResponse, IngestResponse
from app.services.result import ExtractionResult, Lab, Medication, PageRoute

SNAP = Path(__file__).parent / "snapshots"


def _check(name: str, obj: object) -> None:
    path = SNAP / name
    text = json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if os.environ.get("UPDATE_SNAPSHOTS") == "1" or not path.exists():
        SNAP.mkdir(exist_ok=True)
        path.write_text(text, encoding="utf-8")
    assert text == path.read_text(encoding="utf-8"), f"public contract changed: {name}"


def sample_result() -> ExtractionResult:
    r = ExtractionResult(
        source_kind="pdf", page_count=2,
        routes=[PageRoute(1, "vision", "no_text_layer"), PageRoute(2, "pdf_text", "text_layer_ok", {"chars": 900})],
        document_type="laboratory_report", language="mixed", organization="مختبر النخيل / Nakheel Lab (fictional)",
        report_date_original="١٥/٠٩/١٤٤٧هـ", report_date_iso=None,
        labs=[Lab("Hemoglobin A1c", "7.2", "%", "4.0 - 5.6", "H", 1), Lab("الهيموجلوبين", "١٣٫٥", "g/dL", None, None, 2)],
        medications=[Medication("Doxovent", "200 mg", "oral", "1+0+1", "continue", None, 1)],
        page_texts={2: "page two text", 1: "page one text"},
        warnings=["report_date_hijri_not_converted"],
    )
    return r


def test_public_json_snapshot():
    out = to_public(sample_result(), request_id="00000000-0000-0000-0000-000000000000", document_id="doc_1",
                    include_raw_text=True, review_reasons=["handwriting_present"])
    data = out.model_dump(mode="json")
    assert data["raw_text"] == "page one text\n\npage two text"  # page order, not dict order
    assert data["page_texts"] == [{"page": 1, "text": "page one text"}, {"page": 2, "text": "page two text"}]
    assert data["needs_review"] is True
    _check("public_response_v1_1.json", data)


def test_public_json_schema_snapshot():
    _check("schema_ingest_response.json", IngestResponse.model_json_schema())
    _check("schema_error_response.json", ErrorResponse.model_json_schema())


def test_extraction_method():
    r = sample_result()
    assert extraction_method(r) == "mixed"
    r.routes = [PageRoute(1, "vision", "image_input")]
    assert extraction_method(r) == "vision_llm"
    r.routes = [PageRoute(1, "docx_text", "docx")]
    assert extraction_method(r) == "docx_text_llm"


def test_no_review_reasons_means_no_review():
    out = to_public(sample_result(), request_id="r", document_id=None, include_raw_text=False, review_reasons=[])
    assert out.needs_review is False and out.raw_text is None and out.page_texts is None
