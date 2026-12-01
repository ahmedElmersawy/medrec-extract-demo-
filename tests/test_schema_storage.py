import json
import os

import pytest
from pydantic import ValidationError

from medrec import storage
from medrec.schema import BBox, DocumentExtraction, LLMExtraction, LLMExtractionWithBox


def test_bbox_bounds():
    BBox(page=1, x0=0, y0=0, x1=1, y1=1)
    with pytest.raises(ValidationError):
        BBox(page=1, x0=0, y0=0, x1=1.5, y1=1)
    with pytest.raises(ValidationError):
        BBox(page=0, x0=0, y0=0, x1=1, y1=1)


def _walk(schema):
    if isinstance(schema, dict):
        yield schema
        for v in schema.values():
            yield from _walk(v)
    elif isinstance(schema, list):
        for v in schema:
            yield from _walk(v)


@pytest.mark.parametrize("model", [LLMExtraction, LLMExtractionWithBox])
def test_llm_schema_asks_only_for_raw_reads(model):
    schema = model.model_json_schema()
    props = set()
    for node in _walk(schema):
        props |= set(node.get("properties", {}))
    # The model must NOT be asked for anything code computes.
    for forbidden in ("value_numeric", "flag_computed", "ref_low", "ref_high", "test_name_canonical",
                      "report_date", "needs_review"):
        assert forbidden not in props
    for node in _walk(schema):
        if node.get("type") == "object" and "properties" in node:
            assert node.get("additionalProperties") is False


def test_original_stored_unchanged_and_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDREC_DATA_DIR", str(tmp_path / "data"))
    src = tmp_path / "report.pdf"
    src.write_bytes(b"%PDF-1.7 fake bytes")
    so = storage.store_original(src)
    assert so.path.read_bytes() == src.read_bytes()
    assert so.sha256 == storage.sha256_file(src)
    assert not os.access(so.path, os.W_OK)  # read-only
    assert storage.store_original(src).path == so.path  # idempotent

    doc = DocumentExtraction(document_id="report", file_sha256=so.sha256, approach="a1_native",
                             report_date=None, collection_date=None, lab_name=None, results=[], pages=[],
                             schema_valid=True)
    p = storage.write_extraction("run1", doc)
    assert "originals" not in p.parts and "extracted" in p.parts
    assert json.loads(p.read_text())["file_sha256"] == so.sha256
    assert storage.read_extraction(p) == doc


def test_private_detection(tmp_path, monkeypatch):
    monkeypatch.setenv("MEDREC_DATA_DIR", str(tmp_path))
    assert storage.is_private(tmp_path / "private" / "x.pdf")
    assert not storage.is_private(tmp_path / "synthetic" / "x.pdf")
