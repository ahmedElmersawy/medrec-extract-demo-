"""Contract: real Layer 0 answers (both JSON profiles) go straight into Layer 1. Made-up data only."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
from rec_helpers import H, rec_client

SAMPLE = Path(__file__).resolve().parents[2] / "ingestion" / "samples" / "fhir_lab_and_meds_synthetic.json"


def test_layer0_answers_build_a_record():
    from app.config import Settings as L0Settings
    from app.main import create_app as l0_app

    l0 = TestClient(l0_app(L0Settings(_env_file=None, internal_api_key="k0", llm_provider="mock")))
    data = SAMPLE.read_bytes()
    docs = []
    for i, profile in enumerate(("v1.1", "v1")):
        r = l0.post(f"/api/v1/ai/ingest-upload?profile={profile}", files={"file": ("x.json", data)},
                    headers={"X-Internal-API-Key": "k0"})
        assert r.status_code == 200
        docs.append({"document_id": f"d{i}", "needs_review": r.headers["x-needs-review"] == "true",
                     "extraction": r.json()})
    rec = rec_client().post("/api/v1/ai/build-record", json={"documents": docs}, headers=H).json()
    assert rec["status"] == "success"
    assert {t["catalog_id"] for t in rec["tests"]} == {"hemoglobin", "wbc", "crp"}
    hb = next(t for t in rec["tests"] if t["catalog_id"] == "hemoglobin")
    assert hb["results"][0]["value"] == "13.50" and hb["results"][0]["document_ids"] == ["d0", "d1"]
    assert rec["medications"][0]["history"][0]["frequency"] == "3 times a day"
    assert rec["documents"][1]["duplicate_of"] == "d0"  # the same file twice (v1.1 then v1) is a duplicate
