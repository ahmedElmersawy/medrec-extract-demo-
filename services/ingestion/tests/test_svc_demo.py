"""The /demo upload page: off by default; when on, it holds no secret and is locked down by CSP."""

from __future__ import annotations

from fastapi.testclient import TestClient
from svc_helpers import make_settings

from app.main import create_app


def test_demo_page_off_by_default():
    assert TestClient(create_app(make_settings())).get("/demo").status_code == 404


def test_demo_page_on():
    s = make_settings(demo_page=True)
    r = TestClient(create_app(s)).get("/demo")
    assert r.status_code == 200 and "text/html" in r.headers["content-type"]
    assert "frame-ancestors 'none'" in r.headers["content-security-policy"]
    assert s.internal_api_key.get_secret_value() not in r.text
    assert "/api/v1/ai/ingest-upload" in r.text
