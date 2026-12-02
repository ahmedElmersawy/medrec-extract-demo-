"""App basics: health, provider fallback, request ids, OpenAPI, error shape, unexpected errors."""

from __future__ import annotations

import pytest
import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import make_settings, upload

from app.main import create_app
from app.services.llm import resolve_provider


def test_health_reports_mock_fallback(client):
    body = client.get("/health").json()
    assert body["status"] == "ok"
    assert body["provider"] == "mock" and body["provider_fallback_to_mock"] is True


def test_provider_resolution():
    assert resolve_provider(make_settings()).name == "mock"
    c = resolve_provider(make_settings(anthropic_api_key="sk-test"))
    assert (c.name, c.text_model, c.vision_model, c.fell_back_to_mock) == \
        ("anthropic", "claude-haiku-5-5", "claude-sonnet-5-5", False)
    c = resolve_provider(make_settings(anthropic_api_key="sk-test", vision_model="claude-opus-5-5"))
    assert c.vision_model == "claude-opus-5-5"
    with pytest.raises(ValueError):  # no guessed OpenAI model names
        resolve_provider(make_settings(llm_provider="openai", openai_api_key="sk-test"))


def test_request_id_header_roundtrip(client):
    r = client.get("/health", headers={"X-Request-ID": "abc12345-req"})
    assert r.headers["x-request-id"] == "abc12345-req"
    r = client.get("/health", headers={"X-Request-ID": "bad id with spaces"})
    assert r.headers["x-request-id"] != "bad id with spaces"


def test_openapi_lists_upload_and_error_model(client):
    spec = client.get("/openapi.json").json()
    op = spec["paths"]["/api/v1/ai/ingest-upload"]["post"]
    assert {"200", "401", "413", "415", "422", "502"} <= set(op["responses"])
    assert "ErrorResponse" in spec["components"]["schemas"]


def test_unknown_route_uses_error_shape(client):
    r = client.get("/nope")
    assert r.status_code == 404 and r.json()["error_code"] == "not_found"


def test_unexpected_exception_is_500_error_shape(fixtures_dir, monkeypatch):
    from app import pipeline

    def boom(*a, **k):
        raise RuntimeError("secret document text must not leak")

    monkeypatch.setattr(pipeline, "extract", boom)
    c = TestClient(create_app(make_settings(fixtures_dir)), raise_server_exceptions=False)
    r = upload(c, d.image("png"))
    assert r.status_code == 500
    assert r.json()["error_code"] == "internal_error"
    assert "secret" not in r.text


def test_real_provider_stub_fails_closed(fixtures_dir):
    # with a key set, the (milestone-4) Anthropic adapter is selected; until implemented it must 502
    c = TestClient(create_app(make_settings(fixtures_dir, anthropic_api_key="sk-test")))
    r = upload(c, d.image("png"))
    assert r.status_code == 502 and r.json()["error_code"] == "provider_error"


def test_validation_error_does_not_echo_values(client):
    r = client.post("/api/v1/ai/ingest-upload", headers={"X-Internal-API-Key": "test-internal-key-123"},
                    data={"document_id": "https://secret.example/presigned?sig=XYZ"})
    assert r.status_code == 422 and r.json()["error_code"] == "validation_error"
    assert "secret.example" not in r.text
