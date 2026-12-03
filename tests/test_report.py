"""tools/report.py builds charts + dashboard from a trace (no network, no keys)."""

from __future__ import annotations

import json

from tools import report


def _row(i, fmt, ok=True, scored=True, silent=False):
    return {"doc_id": f"d{i}", "source_format": fmt, "language": "en", "doc_type": "lab", "handwritten": "n",
            "case": "normal", "pages": 1, "valid_json": ok, "scored": scored, "latency_ms": 1000 + i,
            "timings_ms": {"file_detection": 1, "llm_wait": 900, "total": 1000}, "routes": [{"branch": "vision"}],
            "tokens": {"input": 1500, "output": 300}, "cost_usd": 0.01, "needs_review": False, "error_code": None,
            "unpriced_models": [], "models_answered": ["m"],
            "scores": {"ok": ok, "silent_error": silent, "labs_truth": 10, "lab_value_ok": 9, "lab_name_ok": 10,
                       "lab_unit_ok": 10, "lab_range_ok": 10, "meds_truth": 0, "meds_matched": 0, "med_dosage_ok": 0,
                       "med_frequency_ok": 0, "doc_type_ok": True, "raw_text_cer": None} if scored else None}


def test_report_from_trace(tmp_path, monkeypatch):
    run = tmp_path / "runs" / "r1"
    run.mkdir(parents=True)
    rows = [_row(i, "photo", silent=i == 0) for i in range(4)] + [_row(9, "native_pdf")]
    (run / "trace.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    monkeypatch.setattr(report, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(report, "OUT", tmp_path / "out")
    monkeypatch.setattr(report, "CHARTS", tmp_path / "out" / "charts")
    assert report.main(["r1"]) == 0
    stats = report.group(rows, "source_format")
    assert stats["photo"]["silent"] == 0.25 and stats["photo"]["value_acc"] == 0.9
    assert stats["photo"]["cost_pp"] == 0.01
    page = (tmp_path / "out" / "dashboard.html").read_text()
    assert page.index("silent-error rate") < page.index("By file type")  # headline first
    assert (tmp_path / "out" / "charts" / "silent_error_rate.png").exists()
