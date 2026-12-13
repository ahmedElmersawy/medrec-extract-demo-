"""Scorer, costs and run gating for the ingestion evaluation (no network, no keys)."""

from __future__ import annotations

from pathlib import Path

import pytest

from medrec.costs import image_tokens, llm_cost
from medrec.eval import ingestion as ev
from medrec.eval.scoring import score_document

TRUTH = {
    "scored_fields": ["labs", "medications", "document_type", "report_date"],
    "document_type": "laboratory_report", "report_date_expected": "2026-03-25",
    "results": [
        {"test_name_raw": "Hemoglobin", "value_raw": "١٣٫٥", "unit_raw": "g/dL", "ref_range_raw": "13.0 - 17.0",
         "flag_printed": None, "page": 1},
        {"test_name_raw": "WBC", "value_raw": "13.8", "unit_raw": "x10^9/L", "ref_range_raw": "4.0 - 11.0",
         "flag_printed": "H", "page": 1},
    ],
    "medications": [{"name": "Augmentin", "dosage": "1 g", "frequency": "1+0+1", "page": 1}],
}


def pred(**kw):
    base = {"needs_review": False, "document_type": "laboratory_report", "report_date": "2026-03-25",
            "routes": [{"page": 1, "branch": "vision", "reason": "image_input"}],
            "labs": [{"test_name": "Hemoglobin", "value": "13.5", "unit": "g/dl", "reference_range": "13.0-17.0",
                      "flag": None, "page": 1},
                     {"test_name": "WBC", "value": "13.8", "unit": "x10^9/L", "reference_range": "4.0 - 11.0",
                      "flag": "H", "page": 1}],
            "medications": [{"name": "Augmentin", "dosage": "1 g", "frequency": "1+0+1", "page": 1}]}
    base.update(kw)
    return base


def test_perfect_prediction_digits_normalised():
    s = score_document("d", TRUTH, pred())
    assert (s.labs_matched, s.lab_value_ok, s.lab_unit_ok, s.lab_range_ok, s.lab_flag_ok) == (2, 2, 2, 2, 2)
    assert s.wrong_values == 0 and not s.silent_error and s.doc_type_ok and s.report_date_ok


def test_wrong_value_unflagged_is_silent_error_flagged_is_not():
    p = pred()
    p["labs"][0]["value"] = "13.8"  # the classic OCR slip
    assert score_document("d", TRUTH, p).silent_error
    p["needs_review"] = True
    s = score_document("d", TRUTH, p)
    assert s.wrong_values == 1 and not s.silent_error


def test_invented_and_missing_items():
    p = pred()
    p["labs"].append({"test_name": "CRP", "value": "4.1", "unit": "mg/L", "reference_range": None, "flag": None,
                      "page": 1})
    p["medications"] = []
    s = score_document("d", TRUTH, p)
    assert s.labs_extra == 1 and s.wrong_values == 1 and s.silent_error  # invented value
    assert s.meds_matched == 0  # a missing medication is a miss, not a silent error by itself


def test_expected_error_and_scoped_pages():
    assert score_document("n", {"expected": {"error_code": "encrypted_document"}}, None,
                          error_code="encrypted_document").expected_ok
    t = dict(TRUTH, scored_pages=[1])
    p = pred()
    p["labs"].append({"test_name": "X", "value": "1", "unit": None, "reference_range": None, "flag": None, "page": 5})
    assert score_document("d", t, p).labs_extra == 0  # out-of-scope page ignored


def test_cost_from_fake_usage_and_unpriced_fallback():
    c = llm_cost("claude-sonnet-5-5", input_tokens=1_000_000, output_tokens=100_000)
    assert c.priced and c.usd == pytest.approx(2.0 + 1.0)
    h = llm_cost("claude-haiku-5-5", input_tokens=150_000, output_tokens=1_000)  # > 100K: long-context tier
    assert h.usd == pytest.approx(150_000 * 0.50 / 1e6 + 1_000 * 2.50 / 1e6)
    assert not llm_cost("claude-some-fallback", input_tokens=10, output_tokens=10).priced  # never guessed
    assert image_tokens(1568, 1109) == 56 * 40


def test_holdout_locked():
    assert ev.main(["--split", "holdout", "--dry-run"]) == 2


@pytest.mark.skipif(not (Path(__file__).resolve().parents[1] / "data" / "synthetic" / "01_digital_en.pdf").is_file(),
                    reason="run `make dataset` first")
def test_real_run_holds_and_asks(monkeypatch, capsys):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test-not-used")
    monkeypatch.delenv("CLEARED_DATASETS", raising=False)
    monkeypatch.setattr("builtins.input", lambda *_: "n")  # decline at the confirmation prompt: no call is made
    rc = ev.main(["--datasets", "egypt_labs,synthetic", "--limit-per-dataset", "2"])
    out = capsys.readouterr().out
    assert rc == 1 and "[hold] egypt_labs" in out and "aborted" in out and "egypt_labs" not in out.split("selected")[1]


def test_part1_expected_dates():
    assert ev._part1_expected_date("2026-03-04", "2026-03-04") == "2026-03-04"
    assert ev._part1_expected_date("04/03/2026", "2026-03-04") is None
    assert ev._part1_expected_date("25/03/2026", "2026-03-25") == "2026-03-25"
    assert ev._part1_expected_date("04 Mar 2026", "2026-03-04") == "2026-03-04"
