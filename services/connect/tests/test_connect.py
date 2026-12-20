"""Connect service: sign-in, tokens, reading and splitting the record, files, safety. Made-up patient only."""

from __future__ import annotations

import base64
import hashlib
import json
import logging
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
import respx
from connect.directory import Directory, Provider, _make
from connect.fetch import group
from connect_helpers import (
    ACCESS,
    BASE,
    DR,
    NOTE,
    PATIENT,
    PID,
    RED,
    REFRESH,
    REVOKE,
    TOKEN,
    H,
    client,
    mount_ehr,
    pem,
    searchset,
    smart_config,
)
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding


def _b64d(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


# ---------- finding a hospital ----------

def test_providers_search_by_name_facility_and_state(tmp_path):
    c = client(tmp_path)
    r = c.get("/api/v1/connect/providers", params={"q": "example gen"}, headers=H)
    j = r.json()
    assert r.status_code == 200 and j["directory_built"] == "2026-12-18"
    p = j["providers"][0]
    assert p["provider_id"] == PID and p["matched_place"] == "Example General Hospital, Boston, MA"
    assert p["available"] is True and p["vendor_name"] == "Epic (MyChart)"
    assert c.get("/api/v1/connect/providers", params={"q": "example", "state": "TX"}, headers=H).json()[
        "providers"] == []
    names = [x["name"] for x in c.get("/api/v1/connect/providers", params={"q": "athena"}, headers=H).json()[
        "providers"]]
    assert names == ["athenahealth: practices on athenaOne"]
    ath = c.get("/api/v1/connect/providers", params={"q": "athena"}, headers=H).json()["providers"][0]
    assert ath["available"] is False  # no athena client id set here
    assert c.get("/api/v1/connect/providers", params={"q": "x"}).status_code == 401


def test_search_words_are_whole_words_except_the_last():
    d = Directory([_make("epic", "AACI", "https://a.example/fhir", places=[["Joseph A Santiesteban MD", "Pittsburgh",
                                                                            "PA"]]),
                   _make("epic", "Bay Area", "https://b.example/fhir", places=[["Neurocare", "San Jose", "CA"]]),
                   _make("epic", "St. Luke’s", "https://c.example/fhir")])
    assert [p.name for p, _ in d.search("san jose")] == ["Bay Area"]
    assert [p.name for p, _ in d.search("st lukes")] == ["St. Luke’s"]
    assert [p.name for p, _ in d.search("bay ar")] == ["Bay Area"]


def test_test_servers_only_outside_production(tmp_path, monkeypatch):
    names = [p.name for p in Directory.load(None, include_test=True).providers.values()]
    assert any("made-up" in n for n in names)
    assert not any("made-up" in n for n in (p.name for p in Directory.load(None, include_test=False)
                                             .providers.values()))


# ---------- sign-in ----------

@respx.mock
def test_start_gives_pkce_s256_state_and_audience(tmp_path):
    mount_ehr(respx)
    c = client(tmp_path)
    r = c.post("/api/v1/connect/start", json={"provider_id": PID, "redirect_uri": RED}, headers=H)
    j = r.json()
    assert r.status_code == 200 and r.headers["cache-control"] == "no-store"
    q = parse_qs(urlsplit(j["authorize_url"]).query)
    assert q["code_challenge_method"] == ["S256"] and q["aud"] == [BASE] and q["state"] == [j["state"]]
    assert q["redirect_uri"] == [RED] and q["client_id"] == ["epic-client-1"]
    assert "offline_access" in q["scope"][0] and "patient/Observation.read" in q["scope"][0]
    challenge = base64.urlsafe_b64encode(hashlib.sha256(j["code_verifier"].encode()).digest()).rstrip(b"=").decode()
    assert q["code_challenge"] == [challenge] and 43 <= len(j["code_verifier"]) <= 128
    j2 = c.post("/api/v1/connect/start", json={"provider_id": PID, "redirect_uri": RED}, headers=H).json()
    assert j2["state"] != j["state"] and j2["code_verifier"] != j["code_verifier"]


@respx.mock
def test_start_refusals(tmp_path):
    mount_ehr(respx)
    c = client(tmp_path)
    body = {"provider_id": PID, "redirect_uri": RED}
    r = c.post("/api/v1/connect/start", json=body, headers={"X-Internal-API-Key": H["X-Internal-API-Key"]})
    assert r.status_code == 403 and r.json()["error_code"] == "consent_required"
    r = c.post("/api/v1/connect/start", json={**body, "redirect_uri": "https://evil.example/cb"}, headers=H)
    assert r.json()["error_code"] == "redirect_not_allowed"
    assert c.post("/api/v1/connect/start", json={**body, "provider_id": "epic-ffffffffffff"},
                  headers=H).json()["error_code"] == "unknown_provider"
    r = c.post("/api/v1/connect/start", json={**body, "provider_id": "athena-all"}, headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "provider_not_configured"


@respx.mock
def test_server_without_pkce_or_with_unsafe_addresses_is_refused(tmp_path):
    c = client(tmp_path)
    route = respx.get(f"{BASE}/.well-known/smart-configuration")
    body = {"provider_id": PID, "redirect_uri": RED}
    route.mock(return_value=httpx.Response(200, json=smart_config(code_challenge_methods_supported=["plain"])))
    assert c.post("/api/v1/connect/start", json=body, headers=H).json()["error_code"] == "provider_error"
    c = client(tmp_path)  # new app: no cached discovery
    route.mock(return_value=httpx.Response(200, json=smart_config(token_endpoint="http://fhir.hospital.example/t")))
    assert c.post("/api/v1/connect/start", json=body, headers=H).json()["error_code"] == "provider_error"


def test_private_address_is_refused(tmp_path):
    c = client(tmp_path, resolver=lambda host: ["10.0.0.5"])
    r = c.post("/api/v1/connect/start", json={"provider_id": PID, "redirect_uri": RED}, headers=H)
    assert r.json()["error_code"] == "provider_error" and "public" in r.json()["message"]


@respx.mock
def test_token_uses_a_signed_rs384_assertion_and_never_logs_secrets(tmp_path, caplog):
    mount_ehr(respx)
    seen = {}

    def token(request: httpx.Request) -> httpx.Response:
        seen.update({k: v[0] for k, v in parse_qs(request.content.decode()).items()})
        return httpx.Response(200, json={"access_token": ACCESS, "refresh_token": REFRESH, "expires_in": 3600,
                                         "token_type": "Bearer", "scope": "patient/*.read", "patient": PATIENT})

    respx.post(TOKEN).mock(side_effect=token)
    c = client(tmp_path)
    caplog.set_level(logging.INFO, logger="connect")
    r = c.post("/api/v1/connect/token", json={"provider_id": PID, "code": "one-time-code-XYZ",
                                              "code_verifier": "v" * 50, "redirect_uri": RED}, headers=H)
    j = r.json()
    assert r.status_code == 200 and j["access_token"] == ACCESS and j["refresh_token"] == REFRESH
    assert j["patient"] == PATIENT and j["client_auth"] == "private_key_jwt"
    assert seen["grant_type"] == "authorization_code" and seen["code_verifier"] == "v" * 50
    head, claims, sig = seen["client_assertion"].split(".")
    h, cl = json.loads(_b64d(head)), json.loads(_b64d(claims))
    assert h["alg"] == "RS384" and cl["iss"] == cl["sub"] == "epic-client-1" and cl["aud"] == TOKEN
    assert cl["exp"] - cl["iat"] <= 300
    pub = serialization.load_pem_private_key(pem().encode(), None).public_key()
    pub.verify(_b64d(sig), f"{head}.{claims}".encode(), padding.PKCS1v15(), hashes.SHA384())  # raises if bad
    jwks = c.get("/.well-known/jwks.json").json()["keys"][0]
    assert jwks["kid"] == h["kid"] and jwks["alg"] == "RS384" and "d" not in jwks
    for secret in (ACCESS, REFRESH, "one-time-code-XYZ", PATIENT, "v" * 50):
        assert secret not in caplog.text


@respx.mock
def test_public_client_without_a_key(tmp_path):
    mount_ehr(respx)
    seen = {}

    def token(request: httpx.Request) -> httpx.Response:
        seen.update({k: v[0] for k, v in parse_qs(request.content.decode()).items()})
        return httpx.Response(200, json={"access_token": ACCESS, "patient": PATIENT})

    respx.post(TOKEN).mock(side_effect=token)
    c = client(tmp_path, key=False)
    j = c.post("/api/v1/connect/token", json={"provider_id": PID, "code": "abcd", "code_verifier": "v" * 50,
                                              "redirect_uri": RED}, headers=H).json()
    assert j["client_auth"] == "public" and j["refresh_token"] is None and "client_assertion" not in seen
    assert seen["client_id"] == "epic-client-1"
    assert c.get("/.well-known/jwks.json").status_code == 404


@respx.mock
def test_token_failures(tmp_path):
    mount_ehr(respx)
    c = client(tmp_path)
    body = {"provider_id": PID, "code": "abcd", "code_verifier": "v" * 50, "redirect_uri": RED}
    respx.post(TOKEN).mock(return_value=httpx.Response(400, json={"error": "invalid_grant"}))
    assert c.post("/api/v1/connect/token", json=body, headers=H).json()["error_code"] == "authorization_failed"
    respx.post(TOKEN).mock(return_value=httpx.Response(200, json={"access_token": ACCESS}))
    assert c.post("/api/v1/connect/token", json=body, headers=H).json()["error_code"] == "provider_error"
    respx.post(TOKEN).mock(return_value=httpx.Response(503))
    r = c.post("/api/v1/connect/token", json=body, headers=H)
    assert r.status_code == 503 and r.json()["error_code"] == "provider_unavailable"
    respx.post(TOKEN).mock(side_effect=httpx.ConnectTimeout("slow"))
    assert c.post("/api/v1/connect/token", json=body, headers=H).json()["error_code"] == "provider_unavailable"


@respx.mock
def test_refresh_keeps_an_unrotated_refresh_token(tmp_path):
    mount_ehr(respx)
    respx.post(TOKEN).mock(return_value=httpx.Response(200, json={"access_token": "new-access-1"}))
    c = client(tmp_path)
    j = c.post("/api/v1/connect/refresh", json={"provider_id": PID, "refresh_token": REFRESH}, headers=H).json()
    assert j["access_token"] == "new-access-1" and j["refresh_token"] == REFRESH and j["patient"] is None


# ---------- reading the record ----------

@respx.mock
def test_fetch_splits_the_record_into_dated_documents(tmp_path):
    mount_ehr(respx)
    c = client(tmp_path)
    r = c.post("/api/v1/connect/fetch", json={"provider_id": PID, "access_token": ACCESS, "patient": PATIENT},
               headers=H)
    j = r.json()
    assert r.status_code == 200
    kinds = [(d["kind"], d["date"]) for d in j["documents"]]
    assert kinds == [("summary", None), ("report", "2026-03-02"), ("lab_results", "2026-05-10"),
                     ("vital_signs", "2026-05-10")]
    report = j["documents"][1]["bundle"]["entry"]
    assert [e["resource"]["id"] for e in report] == ["dr1", "hb1", "wbc1"]  # absolute and relative references
    assert "Madeup" not in r.text  # the Patient resource is never returned
    assert j["skipped"] == ["DocumentReference"]  # 403: not shared by the patient
    assert [a["url"] for a in j["attachments"]] == ["Binary/pdf-cbc"] and j["attachments"][0]["layer0_reads"]
    auth = [c.request.headers["authorization"] for c in respx.calls if "/Observation" in str(c.request.url)]
    assert auth and all(a == f"Bearer {ACCESS}" for a in auth)
    again = c.post("/api/v1/connect/fetch", json={"provider_id": PID, "access_token": ACCESS, "patient": PATIENT},
                   headers=H).json()
    assert [d["document_id"] for d in again["documents"]] == [d["document_id"] for d in j["documents"]]


@respx.mock
def test_fetch_lists_notes_and_marks_what_layer0_reads(tmp_path):
    mount_ehr(respx)
    respx.get(f"{BASE}/DocumentReference").mock(return_value=httpx.Response(200, json=searchset(NOTE)))
    j = client(tmp_path).post("/api/v1/connect/fetch", json={"provider_id": PID, "access_token": ACCESS,
                                                             "patient": PATIENT}, headers=H).json()
    notes = [(a["content_type"], a["layer0_reads"], a["title"]) for a in j["attachments"] if a["date"] == "2026-05-11"]
    assert notes == [("text/html", False, "Discharge summary"), ("application/pdf", True, "Discharge summary")]


@respx.mock
def test_fetch_since_and_its_fallback(tmp_path):
    mount_ehr(respx, labs_page2=False)

    def reports(request: httpx.Request) -> httpx.Response:
        if "date" in request.url.params:
            return httpx.Response(400, json={"resourceType": "OperationOutcome"})  # filter not supported
        return httpx.Response(200, json=searchset(DR))

    respx.get(f"{BASE}/DiagnosticReport").mock(side_effect=reports)
    j = client(tmp_path).post("/api/v1/connect/fetch", json={"provider_id": PID, "access_token": ACCESS,
                                                             "patient": PATIENT, "since": "2026-04-01"},
                              headers=H).json()
    obs_calls = [c.request.url.params.get("date") for c in respx.calls if "/Observation" in str(c.request.url)]
    assert set(obs_calls) == {"ge2026-04-01"}
    assert "report" not in [d["kind"] for d in j["documents"]]  # read without the filter, then dropped as old
    assert j["next_since"] < j["fetched_at"][:10]


@respx.mock
def test_fetch_errors_and_paging_rules(tmp_path):
    mount_ehr(respx)
    c = client(tmp_path)
    body = {"provider_id": PID, "access_token": ACCESS, "patient": PATIENT}
    respx.get(f"{BASE}/Observation").mock(return_value=httpx.Response(200, json=searchset(
        next_url="https://elsewhere.example/Observation?page=2")))
    assert c.post("/api/v1/connect/fetch", json=body, headers=H).json()["error_code"] == "provider_error"
    respx.get(f"{BASE}/AllergyIntolerance").mock(return_value=httpx.Response(401))
    r = c.post("/api/v1/connect/fetch", json=body, headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "token_expired"
    r = c.post("/api/v1/connect/fetch", json={**body, "patient": "../../x"}, headers=H)
    assert r.status_code == 422 and "../../x" not in r.text


def test_group_skips_entered_in_error_and_empty_reports():
    p = Provider("epic-0123456789ab", "x", "epic", BASE)
    docs, _ = group(p, [{**DR, "status": "entered-in-error"}, {**DR, "id": "dr2", "result": []}])
    assert docs == []


# ---------- files ----------

@respx.mock
def test_attachment_raw_and_fhir_binary(tmp_path):
    mount_ehr(respx)
    pdf = b"%PDF-1.7 made-up report"
    respx.get(f"{BASE}/Binary/pdf-cbc").mock(return_value=httpx.Response(200, content=pdf, headers={
        "content-type": "application/pdf"}))
    respx.get(f"{BASE}/Binary/b64").mock(return_value=httpx.Response(200, json={
        "resourceType": "Binary", "contentType": "application/pdf", "data": base64.b64encode(pdf).decode()}))
    c = client(tmp_path)
    for url in ("Binary/pdf-cbc", f"{BASE}/Binary/b64"):
        r = c.post("/api/v1/connect/attachment", json={"provider_id": PID, "access_token": ACCESS, "url": url,
                                                       "content_type": "application/pdf"}, headers=H)
        assert r.status_code == 200 and r.content == pdf and r.headers["content-type"] == "application/pdf"
    r = c.post("/api/v1/connect/attachment", json={"provider_id": PID, "access_token": ACCESS,
                                                   "url": "https://elsewhere.example/Binary/x"}, headers=H)
    assert r.json()["error_code"] == "provider_error"
    small = client(tmp_path, connect_max_attachment_bytes=10)
    r = small.post("/api/v1/connect/attachment", json={"provider_id": PID, "access_token": ACCESS,
                                                       "url": "Binary/pdf-cbc"}, headers=H)
    assert r.status_code == 413 and r.json()["error_code"] == "attachment_too_large"


@respx.mock
def test_disconnect_revokes_where_offered(tmp_path):
    mount_ehr(respx)
    respx.post(REVOKE).mock(return_value=httpx.Response(200))
    c = client(tmp_path)
    j = c.post("/api/v1/connect/disconnect", json={"provider_id": PID, "token": REFRESH},
               headers={"X-Internal-API-Key": H["X-Internal-API-Key"]}).json()
    assert j["revoked"] is True
    respx.post(REVOKE).mock(return_value=httpx.Response(503))
    assert c.post("/api/v1/connect/disconnect", json={"provider_id": PID, "token": REFRESH},
                  headers=H).json()["revoked"] is False


# ---------- the backend's next step works: every document is a FHIR file Layer 0 reads ----------

@respx.mock
def test_every_document_is_read_by_layer0(tmp_path):
    from app.services.fhir_reader import read_fhir

    mount_ehr(respx)
    j = client(tmp_path).post("/api/v1/connect/fetch", json={"provider_id": PID, "access_token": ACCESS,
                                                             "patient": PATIENT}, headers=H).json()
    got = {}
    for d in j["documents"]:
        r = read_fhir(json.dumps(d["bundle"]).encode(), max_resources=1000)
        got[d["kind"]] = (len(r.labs), len(r.vitals), len(r.medications), len(r.allergies), len(r.conditions),
                          (r.report_date_original or "")[:10])
    assert got["report"] == (2, 0, 0, 0, 0, "2026-03-02")
    assert got["lab_results"] == (1, 0, 0, 0, 0, "2026-05-10")
    assert got["vital_signs"] == (0, 1, 0, 0, 0, "2026-05-10")
    assert got["summary"][2:5] == (1, 1, 1)


def test_directory_builder_reads_brands_and_endpoint_bundles():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[3] / "tools" / "build_connect_directory.py"
    spec = importlib.util.spec_from_file_location("build_connect_directory", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rows_from_bundle = mod.rows_from_bundle

    epic = {"resourceType": "Bundle", "entry": [
        {"fullUrl": "urn:uuid:e1", "resource": {"resourceType": "Endpoint", "id": "e1", "status": "active",
                                                "address": "https://fhir.example.org/R4/"}},
        {"fullUrl": "urn:uuid:b1", "resource": {"resourceType": "Organization", "id": "b1", "name": "Example Health",
                                                "address": [{"state": "MA"}],
                                                "endpoint": [{"reference": "urn:uuid:e1"}]}},
        {"fullUrl": "urn:uuid:f1", "resource": {"resourceType": "Organization", "id": "f1",
                                                "name": "Example Kids Clinic", "partOf": {"reference": "urn:uuid:b1"},
                                                "address": [{"city": "SALEM", "state": "MA"}]}},
        {"fullUrl": "urn:uuid:b2", "resource": {"resourceType": "Organization", "id": "b2",
                                                "name": "Epic Sandbox", "endpoint": [{"reference": "urn:uuid:e1"}]}}]}
    rows = rows_from_bundle("epic", epic)
    assert len(rows) == 1 and rows[0]["fhir_base"] == "https://fhir.example.org/R4"
    assert rows[0]["places"] == [["Example Kids Clinic", "Salem", "MA"]] and rows[0]["states"] == ["MA"]
    oracle = {"resourceType": "Bundle", "entry": [
        {"resource": {"resourceType": "Endpoint", "id": "x1", "address": "https://fhir-myrecord.cerner.com/r4/x1/"}},
        {"resource": {"resourceType": "Organization", "id": "Ox1", "name": "Example Medical Center",
                      "address": [{"city": "Kansas City", "state": "MO"}], "endpoint": [{"reference": "Endpoint/x1"}]}}]}
    rows = rows_from_bundle("oracle", oracle)
    assert [(r["name"], r["states"]) for r in rows] == [("Example Medical Center", ["MO"])]


@pytest.mark.parametrize("path", ["/health", "/api/v1/connect/providers"])
def test_health_and_auth(tmp_path, path):
    c = client(tmp_path)
    assert c.get(path).status_code == (200 if path == "/health" else 401)
