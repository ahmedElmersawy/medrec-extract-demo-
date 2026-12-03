"""Feature 0 synthetic dataset: truth agrees with the files. Skips if `dataset.f0.produce` hasn't run."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pymupdf
import pytest

from dataset.generate import sha256
from medrec import REPO_ROOT
from medrec.textlayer import classify_page

OUT = REPO_ROOT / "data" / "synthetic_f0"
TRUTHS = sorted(OUT.glob("*.truth.json"))
needs = pytest.mark.skipif(not TRUTHS, reason="run `uv run python -m dataset.f0.produce` first")


def load(kind=None, fmt=None):
    ts = [json.loads(p.read_text(encoding="utf-8")) for p in TRUTHS]
    return [t for t in ts if (kind is None or t["kind"] == kind) and (fmt is None or t["source_format"] == fmt)]


@needs
def test_counts_and_files():
    ts = load()
    by_kind: dict[str, int] = {}
    for t in ts:
        if not t["document_id"].startswith("heic_"):
            by_kind[t["kind"]] = by_kind.get(t["kind"], 0) + 1
    assert sum(by_kind.values()) == 130
    assert by_kind["lab"] == 40 + 12 + 10 + 5 + 5  # lab_ar + docx labs + multipage + mixed + broken
    assert by_kind["rx"] == 23 and by_kind["sick_leave"] == 10 and by_kind["vaccination"] == 10
    assert sum(t["document_id"].startswith("heic_") for t in ts) == 40
    for t in ts:
        f = OUT / t["file"]
        assert f.exists() and sha256(f) == t["file_sha256"], t["document_id"]
        assert t["status"] == "verified" and t["generator"]["synthetic"] is True


@needs
def test_native_english_values_are_on_their_page():
    checked = 0
    for t in load(fmt="native_pdf"):
        if t["language"] != "en" or t["kind"] in ("negative",):
            continue
        doc = pymupdf.open(OUT / t["file"])
        for r in t["results"]:
            assert r["value_raw"] in doc[r["page"] - 1].get_text(), (t["document_id"], r["tid"])
            checked += 1
        for m in t["medications"]:
            assert m["name"].split(" (")[0] in doc[m["page"] - 1].get_text(), (t["document_id"], m["name"])
    assert checked > 200


@needs
def test_docx_values_present():
    sys.path.insert(0, str(REPO_ROOT / "services" / "ingestion"))
    from app.services.docx_reader import read_docx

    for t in load(fmt="docx"):
        text = read_docx((OUT / t["file"]).read_bytes()).text
        for r in t["results"]:
            assert r["value_raw"] in text and r["test_name_raw"] in text
        for m in t["medications"]:
            assert m["name"] in text and (m["dosage"] is None or m["dosage"] in text)


@needs
def test_expected_routes():
    for t in load():
        exp = t.get("expected", {}).get("branches")
        if not exp:
            continue
        doc = pymupdf.open(OUT / t["file"])
        got = [{"text": "pdf_text", "vision": "vision", "blank": "skipped"}[classify_page(p).kind] for p in doc]
        assert got == exp, (t["document_id"], got)


@needs
def test_negatives_fail_with_expected_codes():
    sys.path.insert(0, str(REPO_ROOT / "services" / "ingestion"))
    from app.errors import ServiceError
    from app.services.filetype import detect

    negs = [t for t in load(kind="negative") if t["expected"].get("error_code")]
    assert len(negs) == 4
    for t in negs:
        with pytest.raises(ServiceError) as e:
            detect((OUT / t["file"]).read_bytes(), max_bytes=20 << 20, max_pages=30, max_megapixels=80)
        assert e.value.error_code == t["expected"]["error_code"]


@needs
def test_heic_copies_share_group_with_source():
    for t in load(fmt="heic"):
        if t["document_id"].startswith("heic_"):
            assert t["group_id"] != t["document_id"]  # grouped with (and split with) its source document
