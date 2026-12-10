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
