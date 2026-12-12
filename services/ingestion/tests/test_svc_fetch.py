"""/ingest-document: SSRF rules (respx-mocked HTTP, injected DNS), size cap, timeout, identical JSON
to /ingest-upload, callback rejection."""

from __future__ import annotations

import httpx
import pytest
import respx
import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import KEY, LAB_EXTRACTION, add_fixture, make_settings, upload

from app.errors import ServiceError
from app.main import create_app
from app.services.fetch import check_url, fetch_bytes, host_allowed

GOOD = "https://phr-bucket.s3.amazonaws.com/usr_1/lab.pdf?X-Amz-Signature=SECRETSIG"
PUBLIC = {"phr-bucket.s3.amazonaws.com": ["52.216.0.10"], "storage.googleapis.com": ["142.250.0.1"],
          "evil.s3.amazonaws.com": ["169.254.169.254"], "other.s3.amazonaws.com": ["52.216.0.11"],
          "v6.s3.amazonaws.com": ["::ffff:10.0.0.1"]}


def resolver(host):
    return PUBLIC.get(host, ["93.184.216.34"])


def settings(**kw):
    return make_settings(**kw)


@pytest.mark.parametrize("url,ok", [
    (GOOD, True),
    ("https://storage.googleapis.com/b/o.pdf", True),
    ("http://phr-bucket.s3.amazonaws.com/x.pdf", False),          # not https
    ("https://example.com/x.pdf", False),                         # host not allowed
    ("https://amazonaws.com/x.pdf", False),                       # *.amazonaws.com needs a subdomain
    ("https://s3.amazonaws.com.evil.com/x.pdf", False),           # suffix trick
    ("https://169.254.169.254/latest/meta-data", False),          # IP literal (metadata service)
    ("https://[::1]/x", False),
    ("https://user:pw@phr-bucket.s3.amazonaws.com/x.pdf", False),  # credentials
    ("https://phr-bucket.s3.amazonaws.com:8443/x.pdf", False),     # non-default port
    ("https://evil.s3.amazonaws.com/x.pdf", False),               # allowed name, resolves to link-local
    ("https://v6.s3.amazonaws.com/x.pdf", False),                 # IPv4-mapped private address
    ("file:///etc/passwd", False),
])
def test_check_url(url, ok):
    if ok:
        check_url(url, settings(), resolver)
    else:
        with pytest.raises(ServiceError) as e:
            check_url(url, settings(), resolver)
        assert e.value.error_code == "url_not_allowed"


def test_host_patterns():
    assert host_allowed("a.b.amazonaws.com", ["*.amazonaws.com"]) and not host_allowed("amazonaws.com", ["*.amazonaws.com"])
    assert host_allowed("Storage.GoogleAPIs.com.", ["storage.googleapis.com"])


@respx.mock
def test_fetch_ok_and_same_host_redirect():
    pdf = d.pdf(["hello world " * 10])
    respx.get(GOOD).mock(return_value=httpx.Response(302, headers={"location": "/usr_1/real.pdf"}))
    respx.get("https://phr-bucket.s3.amazonaws.com/usr_1/real.pdf").mock(return_value=httpx.Response(200, content=pdf))
    assert fetch_bytes(GOOD, settings(), resolver=resolver) == pdf


@respx.mock
@pytest.mark.parametrize("location", [
    "https://169.254.169.254/latest/meta-data/",
    "https://localhost/admin",
    "http://phr-bucket.s3.amazonaws.com/x.pdf",
    "https://other.s3.amazonaws.com/x.pdf",          # allowed host, but a DIFFERENT host
    "https://evil.s3.amazonaws.com/x.pdf",
])
def test_redirects_blocked(location):
    respx.get(GOOD).mock(return_value=httpx.Response(301, headers={"location": location}))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, settings(), resolver=resolver)
    assert e.value.error_code == "url_not_allowed"


@respx.mock
def test_redirect_loop_capped():
    respx.get(GOOD).mock(return_value=httpx.Response(302, headers={"location": GOOD}))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, settings(), resolver=resolver)
    assert e.value.error_code == "url_not_allowed"


@respx.mock
def test_oversized_declared_and_streamed():
    s = settings(max_file_mb=1)
    respx.get(GOOD).mock(return_value=httpx.Response(200, headers={"content-length": str(5 * 1024 * 1024)},
                                                     content=b"x"))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, s, resolver=resolver)
    assert e.value.error_code == "file_too_large"

    def chunks():
        for _ in range(40):
            yield b"x" * 64 * 1024  # 2.5 MB, no content-length

    respx.get(GOOD).mock(return_value=httpx.Response(200, content=chunks()))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, s, resolver=resolver)
    assert e.value.error_code == "file_too_large"


@respx.mock
def test_timeout_and_http_errors():
    respx.get(GOOD).mock(side_effect=httpx.ReadTimeout("slow"))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, settings(), resolver=resolver)
    assert e.value.error_code == "fetch_timeout"
    respx.get(GOOD).mock(return_value=httpx.Response(403))
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, settings(), resolver=resolver)
    assert (e.value.error_code, e.value.http_status) == ("fetch_failed", 502)


@pytest.fixture
def doc_client(fixtures_dir):
    app = create_app(make_settings(fixtures_dir))
    app.state.fetch_resolver = resolver
    return TestClient(app)


def post_doc(client, body, key=KEY):
    return client.post("/api/v1/ai/ingest-document", json=body, headers={"X-Internal-API-Key": key} if key else {})


@respx.mock
def test_both_endpoints_identical_json(doc_client, fixtures_dir):
    data = d.pdf([d.LAB_TEXT, None])
    add_fixture(fixtures_dir, data, LAB_EXTRACTION)
    respx.get(GOOD).mock(return_value=httpx.Response(200, content=data))
    a = post_doc(doc_client, {"file_url": GOOD, "document_id": "doc_1", "mime_type": "image/png"}).json()
    b = upload(doc_client, data, "x.pdf", document_id="doc_1").json()
    assert a["status"] == "success" and a["labs"]
    a.pop("request_id"), b.pop("request_id")
    assert a == b  # same pipeline; client-declared mime_type is ignored


@respx.mock
def test_document_endpoint_errors_never_echo_url(doc_client):
    r = post_doc(doc_client, {"file_url": GOOD.replace("https", "http")})
    assert (r.status_code, r.json()["error_code"]) == (400, "url_not_allowed")
    assert "SECRETSIG" not in r.text
    respx.get(GOOD).mock(return_value=httpx.Response(404))
    r = post_doc(doc_client, {"file_url": GOOD})
    assert (r.status_code, r.json()["error_code"]) == (502, "fetch_failed") and "SECRETSIG" not in r.text


def test_callback_rejected_and_auth(doc_client):
    r = post_doc(doc_client, {"file_url": GOOD, "callback_url": "https://backend/cb"})
    assert (r.status_code, r.json()["error_code"]) == (422, "callback_not_supported")
    assert post_doc(doc_client, {"file_url": GOOD}, key=None).status_code == 401
    r = post_doc(doc_client, {"document_id": "x"})
    assert (r.status_code, r.json()["error_code"]) == (422, "validation_error")


def test_connection_uses_the_checked_address(monkeypatch):
    """No DNS-rebinding window: the TCP connection goes to the address that passed the check, even if a second
    DNS lookup would now answer with a private address. TLS still checks the certificate for the hostname."""
    import httpcore
    import socket

    seen: dict = {}

    def fake_connect(self, host, port, timeout=None, local_address=None, socket_options=None):
        seen["host"], seen["port"] = host, port
        raise httpcore.ConnectError("stop here")

    monkeypatch.setattr(httpcore.SyncBackend, "connect_tcp", fake_connect)
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(2, 1, 6, "", ("127.0.0.1", 443))])  # rebinding
    with pytest.raises(ServiceError) as e:
        fetch_bytes(GOOD, settings(), resolver=resolver)
    assert e.value.error_code == "fetch_failed"
    assert seen == {"host": "52.216.0.10", "port": 443}


def test_unchecked_host_is_never_connected():
    import httpcore

    from app.services.fetch import _PinnedBackend

    with pytest.raises(httpcore.ConnectError):
        _PinnedBackend({"phr-bucket.s3.amazonaws.com": "52.216.0.10"}).connect_tcp("other.example", 443)
