"""The /demo upload page: off by default; when on, it holds no secret and is locked down by CSP."""

from __future__ import annotations

import logging

from app.main import create_app
from fastapi.testclient import TestClient
from svc_helpers import make_settings


def test_demo_page_off_by_default():
    assert TestClient(create_app(make_settings())).get("/demo").status_code == 404


def test_demo_page_on():
    s = make_settings(demo_page=True)
    r = TestClient(create_app(s)).get("/demo")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert s.internal_api_key.get_secret_value() not in r.text
    assert "/api/v1/ai/ingest-upload" in r.text


def test_installable_app_files():
    c = TestClient(create_app(make_settings(demo_page=True)))
    page = c.get("/demo")
    csp = page.headers["content-security-policy"]
    assert "manifest-src 'self'" in csp and "worker-src 'self'" in csp and "connect-src 'self'" in csp
    for path in ("/api/v1/ai/ingest-health-link", "/demo/manifest.webmanifest", 'capture="environment"'):
        assert path in page.text
    m = c.get("/demo/manifest.webmanifest")
    assert m.headers["content-type"].startswith("application/manifest+json")
    share = m.json()["share_target"]
    assert share["action"] == "/demo/share" and share["method"] == "POST" and share["params"]["files"][0]["name"] == "files"
    sw = c.get("/demo/sw.js")
    assert sw.headers["service-worker-allowed"] == "/demo" and "get-shared" in sw.text
    assert "caches." not in sw.text  # the worker stores nothing
    icon = c.get("/demo/icon-512.png")
    assert icon.content[:8] == b"\x89PNG\r\n\x1a\n" and c.get("/demo/icon-7.png").status_code == 404
    r = c.post("/demo/share", files={"files": ("x.pdf", b"%PDF-1.4")}, follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/demo?shared=0"


def test_installable_app_off_by_default():
    c = TestClient(create_app(make_settings()))
    assert c.get("/demo/manifest.webmanifest").status_code == 404 and c.get("/demo/sw.js").status_code == 404


def _demo_client():
    s = make_settings(demo_page=True)
    return TestClient(create_app(s)), {"X-Internal-API-Key": s.internal_api_key.get_secret_value()}


def test_my_record_tab_builds_record_from_sample_patient():
    c, h = _demo_client()
    page = c.get("/demo").text
    assert 'id="t-record"' in page and "/demo/build-record" in page
    sample = c.get("/demo/sample-patient.json").json()
    assert "Not real data" in sample["about"]
    r = c.post("/demo/build-record", json={"documents": sample["documents"]}, headers=h)
    assert r.status_code == 200, r.text
    rec = r.json()
    hba1c = next(t for t in rec["tests"] if t["name"] == "HbA1c")
    assert "الهيموجلوبين السكري التراكمي" in hba1c["other_names"]  # English and Arabic merged
    assert hba1c["change"]["difference"] == "-0.8" and hba1c["change"]["days"] == 91
    assert set(rec["review_reasons"]) >= {"duplicate_documents", "conflicting_values", "undated_results",
                                           "same_test_in_different_units", "source_needs_review"}
    metformin = next(m for m in rec["medications"] if m["name"].startswith("Metformin"))
    assert [e["frequency"] for e in metformin["history"]] == ["twice a day", "three times a day"]
    assert [a["substance"] for a in rec["allergies"]] == ["Penicillin", "روبيان"]
    assert [c["name"] for c in rec["conditions"]][-1] == "Appendicitis"  # resolved: listed last
    assert 'id="t-record"' in page and "rec.allergies" in page
    assert r.headers["cache-control"] == "no-store"


def test_my_record_patient_summary_download():
    c, h = _demo_client()
    assert 'id="rec-ips"' in c.get("/demo").text
    sample = c.get("/demo/sample-patient.json").json()
    r = c.post("/demo/patient-summary", json={"documents": sample["documents"]}, headers=h)
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/fhir+json")
    b = r.json()
    assert b["type"] == "document" and b["entry"][0]["resource"]["resourceType"] == "Composition"
    kinds = {e["resource"]["resourceType"] for e in b["entry"]}
    assert {"AllergyIntolerance", "Condition", "MedicationStatement", "Observation", "Patient"} <= kinds
    assert "undated_results=" in r.headers["x-summary-skipped"]  # the sample has an undated photo
    assert r.headers["cache-control"] == "no-store"
    assert c.post("/demo/patient-summary", json={"documents": sample["documents"]}).status_code == 401
    assert c.post("/demo/patient-summary", content=b"x", headers=h).status_code == 422


def test_my_record_needs_key_and_valid_body():
    c, h = _demo_client()
    assert c.post("/demo/build-record", json={"documents": []}).status_code == 401
    bad = c.post("/demo/build-record", json={"documents": []}, headers=h)
    assert bad.status_code == 422 and bad.json()["error_code"] == "validation_error"
    junk = c.post("/demo/build-record", content=b"not json", headers=h)
    assert junk.status_code == 422 and "not json" not in junk.text


def test_my_record_accepts_a_real_layer0_answer():
    c, h = _demo_client()
    from pathlib import Path
    fhir = (Path(__file__).resolve().parents[1] / "samples" / "fhir_lab_and_meds_synthetic.json").read_bytes()
    ans = c.post("/api/v1/ai/ingest-fhir?profile=v1.1", content=fhir,
                 headers={**h, "Content-Type": "application/fhir+json"})
    assert ans.status_code == 200
    r = c.post("/demo/build-record", json={"documents": [{"document_id": "a", "extraction": ans.json()}]}, headers=h)
    assert r.status_code == 200 and r.json()["tests"]


def test_record_routes_off_without_demo_page():
    c = TestClient(create_app(make_settings()))
    assert c.post("/demo/build-record", json={}).status_code == 404
    assert c.get("/demo/sample-patient.json").status_code == 404


def _wav() -> bytes:
    import io
    import wave
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(16000)
        w.writeframes(b"\0\0" * 8000)
    return b.getvalue()


def test_record_a_visit_tab_runs_the_scribe(monkeypatch):
    for k in ("SCRIBE_STT_PROVIDER", "SCRIBE_LLM_PROVIDER", "SCRIBE_AUDIO_PROVIDER", "SCRIBE_APPROACH"):
        monkeypatch.delenv(k, raising=False)
    c, h = _demo_client()
    page = c.get("/demo")
    assert 'id="t-visit"' in page.text and "/demo/scribe" in page.text
    assert "media-src 'self' blob:" in page.headers["content-security-policy"]
    f = {"file": ("visit.wav", _wav(), "audio/wav")}
    assert c.post("/demo/scribe", files=f, data={"consent_confirmed": "true"}).status_code == 401
    r = c.post("/demo/scribe", files=f, data={"consent_confirmed": "false"}, headers=h)
    assert r.status_code == 422 and r.json()["error_code"] == "consent_required"
    r = c.post("/demo/scribe", files=f, data={"consent_confirmed": "true", "summary_language": "en",
                                              "approach": "A"}, headers=h)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["processing"]["mock"] is True and d["processing"]["approach"] == "A"
    assert d["explanations"]["language"] == "en" and d["medications"][0]["name"] == "Esomeprazole"
    bad = c.post("/demo/scribe", files={"file": ("x.wav", b"not audio", "audio/wav")},
                 data={"consent_confirmed": "true"}, headers=h)
    assert bad.status_code == 415


def test_prepare_for_my_visit_tab_makes_a_brief():
    import base64

    import pytest
    pytest.importorskip("reportlab")
    c, h = _demo_client()
    page = c.get("/demo").text
    assert 'id="t-brief"' in page and "/demo/visit-brief" in page
    sample = c.get("/demo/sample-patient.json").json()
    body = {"documents": sample["documents"], "patient": {"reason": "Follow-up (synthetic)", "questions": ["Q1?"]},
            "options": {"language": "both", "as_of": "2026-12-12"}}
    r = c.post("/demo/visit-brief", json=body, headers=h)
    assert r.status_code == 200, r.text
    j = r.json()
    assert base64.b64decode(j["pdf_base64"]).startswith(b"%PDF") and j["content"]["page1"]["tests"]
    assert r.headers["cache-control"] == "no-store"
    assert c.post("/demo/visit-brief", json=body).status_code == 401
    junk = c.post("/demo/visit-brief", content=b"not json", headers=h)
    assert junk.status_code == 422 and "not json" not in junk.text


def test_ask_tab_indexes_pages_and_answers_with_page_citations(monkeypatch):
    for k in ("ASSISTANT_LLM_PROVIDER", "ASSISTANT_EMBED_PROVIDER", "ASSISTANT_LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    c, h = _demo_client()
    page = c.get("/demo").text
    assert 'id="t-ask"' in page and "/demo/ask" in page and "/demo/index-pages" in page
    docs = c.get("/demo/sample-patient.json").json()["documents"]
    eye = next(d for d in docs if d["document_id"] == "sample-eye")
    assert c.post("/demo/index-pages", json={"document_id": "sample-eye", "pages": eye["extraction"]["page_texts"]}
                  ).status_code == 401
    r = c.post("/demo/index-pages", json={"document_id": "sample-eye", "date": "2026-05-10", "title": "Eye screening",
                                          "pages": eye["extraction"]["page_texts"]}, headers=h)
    assert r.status_code == 200, r.text
    chunks = r.json()["chunks"]
    assert [x["page"] for x in chunks] == [1, 2] and all(x["user_id"] == "demo-user" for x in chunks)

    def ask(q, lang="en", **kw):
        out = c.post("/demo/ask", headers=h, json={"question": q, "language": lang, "documents": docs,
                                                   "chunks": chunks, **kw})
        assert out.status_code == 200, out.text
        return out.json()

    a = ask("What did the screening say about retinopathy in the left eye?")
    assert a["answer_type"] == "from_record" and "[1]" in a["answer"]
    assert a["citations"][0]["document_id"] == "sample-eye" and a["citations"][0]["page"] == 2
    assert "sample-eye:p2:1" in [s["chunk_id"] for s in a["search"]] and r.headers["cache-control"] == "no-store"
    hb = ask("What was my last HbA1c?")
    assert hb["citations"]  # structured facts still answer
    assert [r["test"] for blk in hb["blocks"] if blk["kind"] == "results" for r in blk["results"]] == ["HbA1c"]
    # the assistant's events (value_mismatch among them) reach this server's log
    assert logging.getLogger("assistant").handlers
    assert ask("I have chest pain right now")["answer_type"] == "urgent"
    assert ask("هل نتيجة السكر عندي طبيعية؟", "ar")["answer_type"] == "needs_doctor"
    g = ask("Show my HbA1c as a graph")
    assert g["chart"]["name"] == "HbA1c" and len(g["chart"]["points"]) >= 2 and g["citations"]
    assert ask("hello")["answer_type"] == "chat"
    bad = c.post("/demo/ask", headers=h, json={"question": "x", "language": "en", "documents": docs,
                                               "chunks": [{**chunks[0], "embedding": [0.1, 0.2]}]})
    assert bad.status_code == 422 and "embedding model" in bad.json()["message"]
    assert c.post("/demo/ask", headers=h, content=b"not json").status_code == 422


def test_ask_tab_summarises_the_record(monkeypatch):
    for k in ("ASSISTANT_LLM_PROVIDER", "ASSISTANT_EMBED_PROVIDER", "ASSISTANT_LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    c, h = _demo_client()
    assert 'id="a-sum"' in c.get("/demo").text and "/demo/summary" in c.get("/demo").text
    docs = c.get("/demo/sample-patient.json").json()["documents"]
    assert c.post("/demo/summary", json={"language": "en", "documents": docs}).status_code == 401
    for lang in ("en", "ar"):
        r = c.post("/demo/summary", headers=h, json={"language": lang, "documents": docs})
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["summary_type"] == "ai" and j["sections"][0]["kind"] == "overview" and j["citations"]
        assert {"tests", "medicines"} <= {s["kind"] for s in j["sections"]} and r.headers["cache-control"] == "no-store"
    empty = c.post("/demo/summary", headers=h, json={"language": "en", "documents": []}).json()
    assert empty["summary_type"] == "empty"
    assert c.post("/demo/summary", headers=h, content=b"not json").status_code == 422
    assert c.post("/demo/summary", headers=h, json={"language": "xx", "documents": docs}).status_code == 422


def test_test_patients_are_served_and_build_into_records():
    client, h = _demo_client()
    index = client.get("/demo/patients/index.json").json()
    assert [p["id"] for p in index] == ["us1", "us2", "us3", "sa1", "sa2", "sa3"]
    assert client.get("/demo/patients/nobody.json").status_code == 404
    for p in index:
        data = client.get(f"/demo/patients/{p['id']}.json").json()
        assert data["about"].startswith("Made-up patient") and len(data["documents"]) == p["documents"]
        r = client.post("/demo/build-record", headers=h, json={"documents": data["documents"]})
        assert r.status_code == 200, r.text
        rec = r.json()
        assert len(rec["documents"]) == p["documents"] and rec["tests"] and rec["medications"]
