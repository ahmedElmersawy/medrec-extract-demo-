"""HTTP layer: auth, limits, errors never echo data."""

from __future__ import annotations

from rec_helpers import H, doc, lab, rec_client


def test_build_record_http(client):
    body = {"documents": [doc("a", "2026-01-10", [lab("Hb", "12.9", "g/dL")]),
                          doc("b", "2026-03-04", [lab("Hb", "13.5", "g/dL")])]}
    r = client.post("/api/v1/ai/build-record", json=body, headers=H)
    j = r.json()
    assert r.status_code == 200 and j["status"] == "success" and r.headers["x-request-id"] == j["request_id"]
    assert j["tests"][0]["change"]["difference"] == "+0.6" and "normal ranges" in j["notice"]


def test_auth_and_errors(client):
    body = {"documents": [doc("a", "2026-01-10", [lab("SecretTestName", "99")])]}
    assert client.post("/api/v1/ai/build-record", json=body).status_code == 401
    assert client.post("/api/v1/ai/build-record", json=body, headers={"X-Internal-API-Key": "nope"}).status_code == 401
    r = client.post("/api/v1/ai/build-record", json={"documents": []}, headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "validation_error"
    r = client.post("/api/v1/ai/build-record", json={"documents": [{"document_id": "x"}]}, headers=H)
    assert r.status_code == 422 and "SecretTestName" not in r.text
    assert client.get("/health").json()["status"] == "ok"


def test_limits_http():
    c = rec_client(max_documents=1, max_body_bytes=2000)
    body = {"documents": [doc("a", None, [lab("Hb", "1")]), doc("b", None, [lab("Hb", "2")])]}
    r = c.post("/api/v1/ai/build-record", json=body, headers=H)
    assert r.status_code == 413 and r.json()["error_code"] == "too_many_items"
    big = {"documents": [doc("a", None, [lab("Hb", "1" * 3000)])]}
    assert c.post("/api/v1/ai/build-record", json=big, headers=H).json()["error_code"] == "request_too_large"


def test_document_source_is_copied_and_checked(client):
    src = {"provided_by": "patient", "channel": "whatsapp", "received_at": "2026-12-01T09:30:00+03:00",
           "source_app": "Sehhaty"}
    d1 = doc("d1", "2026-11-30", labs=[lab("Hemoglobin", "13.5", "g/dL")]) | {"source": src}
    d2 = doc("d2", "2026-11-30", labs=[lab("WBC", "6.1", "x10^9/L")])
    r = client.post("/api/v1/ai/build-record", json={"documents": [d1, d2]}, headers=H)
    by_id = {d["document_id"]: d for d in r.json()["documents"]}
    assert by_id["d1"]["source"] == src and by_id["d2"]["source"] is None
    for bad in ({"channel": "fax"}, {"channel": "email", "received_at": "yesterday"}, {"provided_by": "patient"}):
        r = client.post("/api/v1/ai/build-record", json={"documents": [doc("d1", None) | {"source": bad}]},
                        headers=H)
        assert r.status_code == 422
