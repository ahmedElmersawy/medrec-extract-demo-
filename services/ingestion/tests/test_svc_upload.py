"""Upload endpoint end to end with the mock provider + zero disk retention."""

from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

import pytest
import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import LAB_EXTRACTION, add_fixture, make_settings, upload

from app.main import create_app
from app.middleware import RequestContextMiddleware


def test_mixed_pdf_with_fixture(client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT, None])  # page 1 native text, page 2 image-only
    add_fixture(fixtures_dir, data, LAB_EXTRACTION)
    body = upload(client, data, "lab.pdf", document_id="doc_1").json()
    assert body["status"] == "success" and body["document_id"] == "doc_1"
    assert body["extraction_method"] == "mixed"
    assert [(r["page"], r["branch"]) for r in body["routes"]] == [(1, "pdf_text"), (2, "vision")]
    assert body["pages_processed"] == 2
    assert [(x["test_name"], x["value"], x["flag"], x["page"]) for x in body["labs"]] == [
        ("Hemoglobin", "13.5", None, 1), ("WBC", "13.8", "H", 1), ("CRP", "<0.5", None, 2)]
    assert body["report_date"] == "2026-03-04"
    assert "Hemoglobin 13.5" in body["raw_text"] and "CRP <0.5 mg/L" in body["raw_text"]
    assert body["needs_review"] is True and body["review_reasons"] == ["mock_provider"]
    assert any(w.startswith("mock_provider") for w in body["warnings"])


def test_include_raw_text_false(client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT, None])
    add_fixture(fixtures_dir, data, LAB_EXTRACTION)
    assert upload(client, data, include_raw_text="false").json()["raw_text"] is None


def test_unknown_file_fails_closed(client):
    body = upload(client, d.image("jpeg")).json()
    assert body["document_type"] == "other" and body["labs"] == []
    assert set(body["review_reasons"]) >= {"mock_provider", "document_type_other"}
    assert body["extraction_method"] == "vision_llm"


def test_docx_and_tiff_routes(client):
    body = upload(client, d.docx()).json()
    assert body["extraction_method"] == "docx_text_llm" and body["routes"][0]["branch"] == "docx_text"
    assert "الهيموجلوبين ١٣٫٥" in body["raw_text"]  # docx text goes straight to raw_text (no LLM transcription)
    body = upload(client, d.tiff(3)).json()
    assert body["pages_processed"] == 3 and {r["reason"] for r in body["routes"]} == {"image_input"}


@pytest.mark.parametrize("data,status,code", [
    (b"", 400, "empty_file"),
    (d.legacy_doc(), 415, "legacy_doc_unsupported"),
    (d.encrypted_pdf(), 422, "encrypted_document"),
    (d.pdf(["p"] * 40), 413, "too_many_pages"),
])
def test_error_shape_and_codes(client, data, status, code):
    r = upload(client, data)
    assert r.status_code == status
    assert r.json() == {"status": "error", "error_code": code, "message": r.json()["message"],
                        "request_id": r.headers["x-request-id"]}


def test_body_over_limit_413(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, max_file_mb=1)))
    r = upload(c, d.image("png", size=(1100, 1100), noise=True))  # ~3.6 MB
    assert r.status_code == 413 and r.json()["error_code"] == "file_too_large"


def test_streamed_body_over_limit_without_content_length():
    """The cap also holds when no Content-Length is sent (chunked upload)."""
    from app.errors import BodyTooLarge

    async def app(scope, receive, send):
        while (await receive()).get("more_body"):
            pass

    chunks = [{"type": "http.request", "body": b"x" * 600, "more_body": True}] * 3

    async def receive():
        return chunks.pop(0)

    async def send(_):
        pass

    mw = RequestContextMiddleware(app, max_body_bytes=1000)
    scope = {"type": "http", "method": "POST", "path": "/api/v1/ai/ingest-upload", "headers": []}
    with pytest.raises(BodyTooLarge):
        asyncio.run(mw(scope, receive, send))


def _snapshot(*dirs: Path) -> set[str]:
    return {str(p) for d_ in dirs for p in d_.rglob("*")}


def test_zero_disk_retention(fixtures_dir, tmp_path, monkeypatch):
    """A 3.6 MB upload (well above Starlette's 1 MB default spool) must never touch disk."""
    scratch = tmp_path / "tmp"
    scratch.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    writes: list[str] = []

    def no_disk(name):
        def fn(*a, **k):
            writes.append(name)
            raise AssertionError(f"{name} called during a request")
        return fn

    c = TestClient(create_app(make_settings(fixtures_dir, max_file_mb=20)))
    data = d.image("png", size=(1100, 1100), noise=True)
    assert len(data) > 3 * 1024 * 1024
    before = _snapshot(scratch, Path(os.getcwd()))
    for name in ("TemporaryFile", "NamedTemporaryFile", "mkstemp", "mkdtemp"):
        monkeypatch.setattr(tempfile, name, no_disk(name))
    r = upload(c, data)
    assert r.status_code == 200, r.text
    assert writes == []
    assert _snapshot(scratch, Path(os.getcwd())) == before


# ---- several files of ONE report (a report sent as several photos) -------------------------------------------

def _multi(client, parts, **form):
    from svc_helpers import KEY
    return client.post("/api/v1/ai/ingest-upload", files=[("files", (f"p{i}", b)) for i, b in enumerate(parts, 1)],
                       data=form, headers={"X-Internal-API-Key": KEY})


def test_several_photos_are_one_report(client, fixtures_dir):
    import hashlib
    import json

    parts = [d.image("jpeg", noise=True), d.image("png", noise=True), d.pdf([None])]
    sha = hashlib.sha256(b"".join(hashlib.sha256(p).digest() for p in parts)).hexdigest()
    ext = dict(LAB_EXTRACTION, labs=[dict(x, page=p) for x, p in zip(LAB_EXTRACTION["labs"], (1, 2, 3))])
    (fixtures_dir / f"{sha}.json").write_text(json.dumps(ext), encoding="utf-8")
    body = _multi(client, parts, document_id="r1").json()
    assert body["status"] == "success" and body["pages_processed"] == 3
    assert [r["page"] for r in body["routes"]] == [1, 2, 3]  # pages in upload order
    assert [x["page"] for x in body["labs"]] == [1, 2, 3]


def test_one_file_in_files_is_the_same_as_file(client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT])
    add_fixture(fixtures_dir, data, LAB_EXTRACTION)
    a = upload(client, data).json()
    b = _multi(client, [data]).json()
    assert a["labs"] == b["labs"] and b["pages_processed"] == 1


@pytest.mark.parametrize("parts,status,code", [
    ([d.image("jpeg"), d.docx()], 415, "unsupported_combination"),
    ([d.image("jpeg"), d.encrypted_pdf()], 422, "encrypted_document"),  # each file still gets every check
    ([d.image("jpeg"), b""], 400, "empty_file"),
    ([d.pdf(["p"] * 20), d.pdf(["p"] * 11)], 413, "too_many_pages"),  # pages count together
    ([d.image("jpeg")] * 11, 413, "too_many_files"),
])
def test_several_files_errors(client, parts, status, code):
    r = _multi(client, parts)
    assert r.status_code == status and r.json()["error_code"] == code


def test_no_file_at_all(client):
    from svc_helpers import KEY
    r = client.post("/api/v1/ai/ingest-upload", data={"document_id": "x"}, headers={"X-Internal-API-Key": KEY})
    assert r.status_code == 422 and r.json()["error_code"] == "validation_error"  # same as before `files` existed
