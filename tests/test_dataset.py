"""Dataset tests. Unit parts always run; checks on generated files skip if `make dataset` hasn't run."""

import json
import random
from pathlib import Path

import pymupdf
import pytest

from dataset.spec import PANELS, Style, make_row
from medrec.parsing import compute_flag, normalize_digits, parse_ref_range, parse_value
from dataset.generate import sha256 as sha256_file

SYN = Path(__file__).resolve().parent.parent / "data" / "synthetic"
TRUTHS = sorted(SYN.glob("*.truth.json"))
needs_data = pytest.mark.skipif(not TRUTHS, reason="run `make dataset` first")


@pytest.mark.parametrize("style", [Style("a", True), Style("c", True, ("*", "*"), decimal_comma=True),
                                   Style("b", False, arabic_digit_prob=1.0)])
def test_generator_truth_agrees_with_independent_parser(style):
    """Truth numbers/flags come from the generator; medrec's parser must reach the same answer."""
    rng = random.Random(0)
    for _ in range(20):
        for tpl in [t for p in PANELS.values() for t in p]:
            row = make_row("x", tpl, style, rng)
            pv, pr = parse_value(row.value_raw), parse_ref_range(row.range_raw)
            assert pv.numeric == pytest.approx(row.value_numeric), row
            assert compute_flag(pv, pr) == row.flag_computed, row


@needs_data
def test_dataset_mix_and_traps():
    truths = [json.loads(p.read_text()) for p in TRUTHS]
    assert len(truths) == 25
    counts = {}
    for t in truths:
        counts[t["doc_type"]] = counts.get(t["doc_type"], 0) + 1
    assert counts == {"digital_en": 5, "digital_ar_en": 4, "scanned": 5, "photo": 5, "multipage": 3, "text_heavy": 3}
    traps = {x for t in truths for x in t["traps"]}
    assert {"printed_H_flag", "mmol_units", "less_than_0_5", "ocr_13_5", "blank_page"} <= traps
    assert sum(t["photo_quality"] == "poor" for t in truths) == 2
    rows = [r for t in truths for r in t["results"]]
    assert any(r["flag_printed"] == "H" for r in rows)
    assert any(r["value_raw"] == "<0.5" for r in rows)
    assert any(r["unit_raw"] == "mmol/L" and r["test_name_canonical"] == "glucose_fasting" for r in rows)
    assert any(r["value_raw"] == "13.5" and r["test_name_canonical"] == "hemoglobin" for r in rows)


@needs_data
@pytest.mark.parametrize("truth_path", TRUTHS, ids=lambda p: p.name.split(".")[0])
def test_truth_matches_file(truth_path):
    t = json.loads(truth_path.read_text())
    f = SYN / t["file"]
    assert sha256_file(f) == t["file_sha256"]
    assert t["generator"]["synthetic"] is True
    for r in t["results"]:
        assert 1 <= r["page"] <= t["page_count"]
        assert r["bbox"] is not None
    if f.suffix != ".pdf":
        return
    doc = pymupdf.open(f)
    assert doc.page_count == t["page_count"]
    for blank in t["blank_pages"]:
        assert doc[blank - 1].get_text().strip() == ""
    if t["medium"] != "digital":
        assert all(not p.get_text().strip() for p in doc)  # image-only "scan"
        return
    # digital: the printed value really sits inside its truth box. Chromium writes Arabic runs
    # into the text layer in VISUAL order (trap "rtl_text_layer_visual_order"), so a value
    # printed in Arabic-Indic digits extracts reversed: "١٥٫٢" -> "٢٫٥١".
    for r in t["results"]:
        page = doc[r["page"] - 1]
        x0, y0, x1, y1 = r["bbox"]
        W, H = page.rect.width, page.rect.height
        clip = pymupdf.Rect(x0 * W - 2, y0 * H - 2, x1 * W + 2, y1 * H + 2)
        text = page.get_text("text", clip=clip).replace(" ", "")
        raw = r["value_raw"].replace(" ", "")
        assert raw in text or raw[::-1] in text, (r["tid"], text)
        if raw != normalize_digits(raw):  # Arabic-Indic digits
            assert "rtl_text_layer_visual_order" in t["traps"]
