"""X-Internal-API-Key: 401 when missing/wrong/unconfigured; constant-time compare."""

from __future__ import annotations

import hmac

import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import KEY, make_settings, upload

from app import security
from app.main import create_app


def test_missing_key_401(client):
    r = upload(client, d.image("png"), key=None)
    assert r.status_code == 401
    body = r.json()
    assert body["status"] == "error" and body["error_code"] == "unauthorized"
    assert body["request_id"] == r.headers["x-request-id"]


def test_wrong_key_401(client):
    assert upload(client, d.image("png"), key=KEY + "x").status_code == 401
    assert upload(client, d.image("png"), key="").status_code == 401


def test_right_key_200(client):
    assert upload(client, d.image("png")).status_code == 200


def test_unconfigured_key_rejects_everything(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, internal_api_key=None)))
    assert upload(c, d.image("png"), key="").status_code == 401
    assert upload(c, d.image("png"), key="anything").status_code == 401


def test_auth_runs_before_reading_the_file(client):
    # an unauthenticated garbage upload gets 401, not a file-type error
    assert upload(client, b"garbage", key=None).json()["error_code"] == "unauthorized"


def test_compare_is_constant_time(client, monkeypatch):
    calls = []
    real = hmac.compare_digest

    def spy(a, b):
        calls.append((len(a), len(b)))
        return real(a, b)

    monkeypatch.setattr(security.hmac, "compare_digest", spy)
    upload(client, d.image("png"), key="short")
    upload(client, d.image("png"))
    assert len(calls) == 2  # every request goes through hmac.compare_digest, whatever the length
    assert security.keys_match("abc", "abc") and not security.keys_match("abc", "abcd")


def test_health_and_docs_need_no_key(client):
    assert client.get("/health").status_code == 200
    assert client.get("/docs").status_code == 200
