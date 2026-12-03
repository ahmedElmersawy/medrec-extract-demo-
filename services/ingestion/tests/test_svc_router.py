"""Per-page router: native / scanned / garbled-Arabic / mixed / blank PDFs -> expected branch + reason."""

from __future__ import annotations

import pymupdf
import pytest
from svc_helpers import upload

from app.services.router_engine import route_pdf
from tests import pdf_fixtures as F


def routes_of(spec):
    with pymupdf.open(stream=F.build_pdf(spec), filetype="pdf") as doc:
        return [(r.page, r.branch, r.reason) for r in route_pdf(doc)]


@pytest.mark.parametrize("spec,expected", [
    ([("text", F.EN_LINES, "en")], [(1, "pdf_text", "text_layer_ok")]),
    ([("text", F.AR_PLAIN, "ar")], [(1, "pdf_text", "text_layer_ok")]),
    ([("text", F.AR_LINES, "ar")], [(1, "vision", "reversed_word_order")]),  # mixed rows extract visually
    ([("scan",)], [(1, "vision", "no_text_layer")]),
    ([("text", F.reversed_lines(F.AR_LINES), "ar")], [(1, "vision", "reversed_arabic_words")]),
    ([("ar_shaped", F.AR_LINES)], [(1, "vision", "presentation_forms")]),
    ([("text", F.with_arabic_indic_digits(F.AR_LINES), "ar")], [(1, "vision", "arabic_indic_digits_in_text_layer")]),
    ([("ocr_scan", F.EN_LINES)], [(1, "vision", "ocr_text_layer_on_scan")]),
    ([("text", F.word_order_reversed_lines(F.AR_LINES + F.AR_PROSE), "ar")], [(1, "vision", "reversed_word_order")]),
    ([("text", F.EN_LINES, "en"), ("scan",), ("text", F.reversed_lines(F.AR_LINES), "ar"), ("blank",)],
     [(1, "pdf_text", "text_layer_ok"), (2, "vision", "no_text_layer"), (3, "vision", "reversed_arabic_words"),
      (4, "skipped", "blank_page")]),
])
def test_route_pdf(spec, expected):
    assert routes_of(spec) == expected


def test_route_signals_are_numbers_only():
    with pymupdf.open(stream=F.build_pdf([("text", F.AR_PLAIN, "ar")]), filetype="pdf") as doc:
        sig = route_pdf(doc)[0].signals
    assert sig and all(isinstance(v, (int, float)) for v in sig.values())


def test_mixed_pdf_through_endpoint(client):
    data = F.build_pdf([("text", F.EN_LINES, "en"), ("scan",), ("text", F.reversed_lines(F.AR_LINES), "ar"),
                        ("blank",)])
    body = upload(client, data).json()
    assert body["extraction_method"] == "mixed" and body["pages_processed"] == 4
    assert [r["branch"] for r in body["routes"]] == ["pdf_text", "vision", "vision", "skipped"]
    assert "text_layer_garbled_fallback_to_vision" in body["review_reasons"]
    assert "Hemoglobin" in body["raw_text"]  # text page's own text, no LLM transcription


def test_plain_scan_and_ocr_layer_are_not_review_triggers(client):
    for spec in ([("scan",)], [("ocr_scan", F.EN_LINES)]):
        body = upload(client, F.build_pdf(spec)).json()
        assert "text_layer_garbled_fallback_to_vision" not in body["review_reasons"]


def test_blank_page_is_not_sent_to_the_model(client, monkeypatch):
    seen: list[list[int]] = []
    provider = client.app.state.provider
    real = provider.extract_from_images

    def spy(inp, ctx):
        seen.append([p for p, _, _ in inp.pages])
        return real(inp, ctx)

    monkeypatch.setattr(provider, "extract_from_images", spy)
    upload(client, F.build_pdf([("scan",), ("blank",), ("scan",)]))
    assert seen == [[1, 3]]


def test_all_blank_is_422(client):
    r = upload(client, F.build_pdf([("blank",), ("blank",)]))
    assert r.status_code == 422 and r.json()["error_code"] == "empty_document"


def test_vision_batches_of_four(client, monkeypatch):
    seen: list[list[int]] = []
    provider = client.app.state.provider
    real = provider.extract_from_images
    monkeypatch.setattr(provider, "extract_from_images",
                        lambda inp, ctx: (seen.append([p for p, _, _ in inp.pages]), real(inp, ctx))[1])
    upload(client, F.build_pdf([("scan",)] * 9))
    assert seen == [[1, 2, 3, 4], [5, 6, 7, 8], [9]]
