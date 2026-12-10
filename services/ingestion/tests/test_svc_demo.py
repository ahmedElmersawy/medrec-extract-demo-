"""The /demo upload page: off by default; when on, it holds no secret and is locked down by CSP."""

from __future__ import annotations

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
