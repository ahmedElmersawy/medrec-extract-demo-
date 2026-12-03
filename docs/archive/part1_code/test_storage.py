"""Archived with storage.py (part 1, paused). Restore both to medrec/ and tests/ to use again."""

import json
import os

import pytest

from medrec import storage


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
