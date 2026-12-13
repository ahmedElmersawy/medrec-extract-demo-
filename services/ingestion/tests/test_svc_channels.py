"""Intake channels beyond plain upload: Apple Health export, SMART Health Cards / Links (+ QR photo),
inbound email, WhatsApp webhook (off by default). All data is made up; no network (requests are injected)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import time
import zipfile
import zlib
from email.message import EmailMessage

import cv2
import numpy as np
import pytest
import svc_docs as d
from app.errors import ServiceError
from app.main import create_app
from app.services import apple_health, health_links
from app.services.email_intake import read_email
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fastapi.testclient import TestClient
from PIL import Image
from svc_helpers import KEY, make_settings, upload
from test_svc_fhir import ALLERGY_R4, COND, CRP, DR, HB, MED, ORG, WBC, bundle, raw

H = {"X-Internal-API-Key": KEY}


def b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def deflate(b: bytes) -> bytes:
    c = zlib.compressobj(9, zlib.DEFLATED, -15)
    return c.compress(b) + c.flush()


# ---------- Apple Health export ----------

EXPORT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE HealthData [
<!ELEMENT HealthData (ExportDate,Me,(Record)*)>
<!ATTLIST HealthData locale CDATA #REQUIRED>
]>
<HealthData locale="en_SA">
 <ExportDate value="2026-03-10 09:00:00 +0300"/>
 <Me HKCharacteristicTypeIdentifierBiologicalSex="HKBiologicalSexNotSet"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" sourceName="Test's Apple Watch" unit="count/min" startDate="2026-03-01 08:00:00 +0300" value="71"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" sourceName="Test's Apple Watch" unit="count/min" startDate="2026-03-03 08:00:00 +0300" value="68"/>
 <Record type="HKQuantityTypeIdentifierHeartRate" sourceName="Test's Apple Watch" unit="count/min" startDate="2026-03-02 08:00:00 +0300" value="75"/>
 <Record type="HKQuantityTypeIdentifierOxygenSaturation" sourceName="Watch" unit="%" startDate="2026-03-02 09:00:00 +0300" value="0.97"/>
 <Record type="HKQuantityTypeIdentifierBloodPressureSystolic" sourceName="Cuff" unit="mmHg" startDate="2026-03-02 10:00:00 +0300" value="121"/>
 <Record type="HKQuantityTypeIdentifierBloodPressureDiastolic" sourceName="Cuff" unit="mmHg" startDate="2026-03-02 10:00:00 +0300" value="79"/>
 <Record type="HKQuantityTypeIdentifierStepCount" sourceName="iPhone" unit="count" startDate="2026-03-02 10:00:00 +0300" value="5000"/>
</HealthData>
"""


def export_zip(xml: str | None = EXPORT_XML, clinical: dict[str, bytes] | None = None) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if xml is not None:
            z.writestr("apple_health_export/export.xml", xml)
            z.writestr("apple_health_export/export_cda.xml", "<ClinicalDocument/>")
        for name, data in (clinical or {}).items():
            z.writestr(f"apple_health_export/clinical-records/{name}", data)
    return buf.getvalue()


def test_apple_health_export_upload(client):
    data = export_zip(clinical={"Observation-1.json": raw(HB), "MedicationRequest-1.json": raw(MED),
                                "AllergyIntolerance-1.json": raw(ALLERGY_R4), "Condition-1.json": raw(COND),
                                "broken.json": b"{not json"})
    body = upload(client, data, "export.zip").json()
    assert body["extraction_method"] == "apple_health_export"
    assert [(v["name"], v["value"], v["unit"]) for v in body["vitals"]] == [
        ("Systolic blood pressure", "121", "mmHg"), ("Diastolic blood pressure", "79", "mmHg"),
        ("Heart rate", "68", "count/min"), ("Heart rate", "75", "count/min"), ("Heart rate", "71", "count/min"),
        ("Oxygen saturation", "97", "%")]  # newest first; Apple's 0.97 "%" shown as 97 %
    assert body["vitals"][2]["measured_at"] == "2026-03-03 08:00:00 +0300"
    assert [x["test_name"] for x in body["labs"]] == ["Hemoglobin"] and len(body["medications"]) == 1
    assert [a["substance"] for a in body["allergies"]] == ["Penicillin"]
    assert [c["name"] for c in body["conditions"]] == ["Type 2 diabetes mellitus"]
    assert "Watch" not in json.dumps(body)  # device names (often a person's name) are never copied
    assert body["needs_review"] is False
    assert any("1 clinical record file(s) could not be read" in w for w in body["warnings"])


def test_apple_health_limits(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, vitals_per_type=1, max_file_mb=0.001,
                                            max_health_export_mb=1)))
    body = upload(c, export_zip(), "export.zip").json()
    assert [v["value"] for v in body["vitals"] if v["name"] == "Heart rate"] == ["68"]
    assert any("latest 1 readings per vital kept (6 readings" in w for w in body["warnings"])
    # the export may be bigger than MAX_FILE_MB (its own limit); a PDF that big may not
    assert upload(c, b"%PDF-1.7" + b"0" * 5000, "a.pdf").json()["error_code"] == "file_too_large"


def test_apple_health_bad_exports():
    s = make_settings(None)
    bomb = EXPORT_XML.replace("]>", '<!ENTITY a "aaaa">]>').replace('locale="en_SA"', 'locale="&a;"')
    with pytest.raises(ServiceError) as e:
        apple_health.read_export(export_zip(bomb), s)
    assert e.value.error_code == "corrupt_file"  # entities are refused (defusedxml)
    with pytest.raises(ServiceError) as e:
        apple_health.read_export(export_zip("<?xml version='1.0'?><Other/>"), s)
    assert e.value.error_code == "unsupported_file_type"
    empty = EXPORT_XML.split(" <Record")[0] + "</HealthData>"
    with pytest.raises(ServiceError) as e:
        apple_health.read_export(export_zip(empty), s)
    assert e.value.error_code == "empty_document"


# ---------- SMART Health Cards ----------

ISS = "https://issuer.example.org/shc"
KEY_EC = ec.generate_private_key(ec.SECP256R1())


def jwk(key: ec.EllipticCurvePrivateKey, kid: str = "k1") -> dict:
    n = key.public_key().public_numbers()
    return {"kty": "EC", "crv": "P-256", "kid": kid, "use": "sig", "alg": "ES256",
            "x": b64(n.x.to_bytes(32, "big")), "y": b64(n.y.to_bytes(32, "big"))}


def card(fhir_bundle: dict, key: ec.EllipticCurvePrivateKey = KEY_EC, kid: str = "k1") -> str:
    header = b64(json.dumps({"alg": "ES256", "zip": "DEF", "kid": kid}).encode())
    payload = {"iss": ISS, "nbf": 1767225600, "vc": {"type": ["https://smarthealth.cards#health-card"],
               "credentialSubject": {"fhirVersion": "4.0.1", "fhirBundle": fhir_bundle}}}
    body = b64(deflate(raw(payload)))  # raw(): decimals written exactly, as a real card has them
    r, s = decode_dss_signature(key.sign(f"{header}.{body}".encode(), ec.ECDSA(hashes.SHA256())))
    return f"{header}.{body}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"


def shc(jws: str) -> str:
    return "shc:/" + "".join(f"{ord(ch) - 45:02d}" for ch in jws)


class FakeNet:
    """Stands in for public_request: maps (method, url) -> bytes; records calls."""

    def __init__(self, routes: dict[tuple[str, str], bytes]) -> None:
        self.routes, self.calls = routes, []

    def __call__(self, method, url, settings, *, json_body=None, max_bytes, headers=None, **_):
        self.calls.append((method, url, json_body, headers))
        key = (method, url.split("?")[0])
        if key not in self.routes:
            raise ServiceError("fetch_failed", "The link's server answered HTTP 404.")
        return self.routes[key], "application/json"


JWKS = ("GET", ISS + "/.well-known/jwks.json")


def test_health_card_verified():
    net = FakeNet({JWKS: json.dumps({"keys": [jwk(KEY_EC)]}).encode()})
    r = health_links.read_health_link(shc(card(bundle(DR, HB, WBC, ORG))), None, make_settings(None), request=net)
    assert [(x.test_name, x.value) for x in r.labs] == [("Hemoglobin", "13.50"), ("WBC", "13.8")]
    assert r.routes[0].reason == "smart_health_card"
    assert r.review_reasons == [] and any("signature verified for issuer.example.org" in w for w in r.warnings)


def test_health_card_bad_signature_and_unreachable_keys():
    other = ec.generate_private_key(ec.SECP256R1())
    net = FakeNet({JWKS: json.dumps({"keys": [jwk(other)]}).encode()})
    with pytest.raises(ServiceError) as e:
        health_links.read_health_link(shc(card(bundle(HB))), None, make_settings(None), request=net)
    assert e.value.error_code == "invalid_signature"  # fail closed
    r = health_links.read_health_link(shc(card(bundle(HB))), None, make_settings(None), request=FakeNet({}))
    assert r.review_reasons == ["health_card_signature_not_checked"]
    with pytest.raises(ServiceError) as e:
        health_links.read_health_link("shc:/1234x", None, make_settings(None), request=FakeNet({}))
    assert e.value.error_code == "invalid_health_link"


# ---------- SMART Health Links ----------

SHL_KEY = bytes(range(32))
MANIFEST = ("POST", "https://shl.example.org/manifest/abc")


def jwe(plain: bytes, key: bytes = SHL_KEY, cty: str = "application/fhir+json") -> str:
    header = b64(json.dumps({"alg": "dir", "enc": "A256GCM", "cty": cty, "zip": "DEF"}).encode())
    iv = b"\x01" * 12
    ct = AESGCM(key).encrypt(iv, deflate(plain), header.encode())
    return f"{header}..{b64(iv)}.{b64(ct[:-16])}.{b64(ct[-16:])}"


def shlink(flag: str = "", exp: float | None = None, url: str = MANIFEST[1]) -> str:
    p = {"url": url, "key": b64(SHL_KEY), "flag": flag, "label": "Synthetic test"}
    if exp is not None:
        p["exp"] = exp
    return "https://viewer.example.org/#shlink:/" + b64(json.dumps(p).encode())


def test_health_link_manifest_with_passcode():
    files = {"files": [
        {"contentType": "application/fhir+json", "embedded": jwe(raw(bundle(DR, HB, WBC, ORG)))},
        {"contentType": "application/fhir+json", "location": "https://files.example.org/f2"},
        {"contentType": "application/smart-health-card",
         "embedded": jwe(json.dumps({"verifiableCredential": [card(bundle(MED))]}).encode())},
        {"contentType": "application/smart-api-access", "embedded": jwe(b"{}")}]}
    net = FakeNet({MANIFEST: json.dumps(files).encode(), JWKS: json.dumps({"keys": [jwk(KEY_EC)]}).encode(),
                   ("GET", "https://files.example.org/f2"): jwe(raw(CRP)).encode()})
    with pytest.raises(ServiceError) as e:
        health_links.read_health_link(shlink("P"), None, make_settings(None), request=net)
    assert e.value.error_code == "passcode_required"
    r = health_links.read_health_link(shlink("P"), "1234", make_settings(None), request=net)
    assert [x.test_name for x in r.labs] == ["Hemoglobin", "WBC", "CRP"] and r.medications[0].name.startswith("Amox")
    assert net.calls[0][2] == {"recipient": "Medical Records app", "embeddedLengthMax": 20971520, "passcode": "1234"}
    assert any("1 linked file(s) of another kind" in w for w in r.warnings)


def test_health_link_direct_expired_and_wrong_key():
    net = FakeNet({("GET", "https://shl.example.org/f"): jwe(raw(HB)).encode()})
    r = health_links.read_health_link(shlink("U", url="https://shl.example.org/f"), None, make_settings(None), request=net)
    assert r.labs[0].value == "13.50" and "recipient=Medical+Records+app" in net.calls[0][1]
    with pytest.raises(ServiceError) as e:
        health_links.read_health_link(shlink(exp=time.time() - 10), None, make_settings(None), request=net)
    assert e.value.error_code == "health_link_expired"
    bad = FakeNet({MANIFEST: json.dumps({"files": [{"contentType": "application/fhir+json",
                                                    "embedded": jwe(raw(HB), key=b"\x00" * 32)}]}).encode()})
    with pytest.raises(ServiceError) as e:
        health_links.read_health_link(shlink(), None, make_settings(None), request=bad)
    assert e.value.error_code == "invalid_health_link"


def qr_png(text: str) -> bytes:
    img = cv2.QRCodeEncoder.create().encode(text)
    img = cv2.resize(img, None, fx=8, fy=8, interpolation=cv2.INTER_NEAREST)
    img = cv2.copyMakeBorder(img, 40, 40, 40, 40, cv2.BORDER_CONSTANT, value=255)
    buf = io.BytesIO()
    Image.fromarray(np.asarray(img)).save(buf, "PNG")
    return buf.getvalue()


def test_health_link_endpoint_link_and_qr(fixtures_dir):
    app = create_app(make_settings(fixtures_dir))
    app.state.health_link_requester = FakeNet({JWKS: json.dumps({"keys": [jwk(KEY_EC)]}).encode()})
    c = TestClient(app)
    code = shc(card(bundle(DR, HB, WBC, ORG)))
    r = c.post("/api/v1/ai/ingest-health-link", data={"link": code, "document_id": "d1"}, headers=H)
    assert r.status_code == 200 and r.json()["extraction_method"] == "health_link"
    assert r.json()["organization"] == "Fictional Lab (synthetic)" and r.json()["document_id"] == "d1"
    r = c.post("/api/v1/ai/ingest-health-link", files={"qr_image": ("qr.png", qr_png(code))}, headers=H)
    assert r.status_code == 200 and [x["value"] for x in r.json()["labs"]] == ["13.50", "13.8"]
    r = c.post("/api/v1/ai/ingest-health-link", files={"qr_image": ("x.png", d.image("png"))}, headers=H)
    assert r.status_code == 422 and r.json()["error_code"] == "qr_not_found"
    r = c.post("/api/v1/ai/ingest-health-link", data={"link": "hello"}, headers=H)
    assert r.status_code == 422 and code not in r.text
    assert c.post("/api/v1/ai/ingest-health-link", data={"link": code}).status_code == 401


# ---------- email ----------

def email(*attachments: tuple[bytes, str, str, str], auth: str | None = None) -> bytes:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = "lab@example.org", "u123@in.example.org", "Your results"
    if auth:
        m["Authentication-Results"] = auth
    m.set_content("Please find your results attached.")
    for data, maintype, subtype, name in attachments:
        m.add_attachment(data, maintype=maintype, subtype=subtype, filename=name)
    return m.as_bytes()


def test_email_attachments(client):
    fwd = EmailMessage()
    fwd["Subject"] = "Fwd"
    fwd.set_content("forwarded")
    fwd.add_attachment(raw(bundle(MED)), maintype="application", subtype="fhir+json", filename="meds.json")
    outer = EmailMessage()
    outer["Authentication-Results"] = "mx.example.org; spf=pass; dkim=pass; dmarc=pass"
    outer.set_content("Results attached")
    outer.add_attachment(raw(bundle(DR, HB, WBC, ORG)), maintype="application", subtype="json", filename="labs.json")
    outer.add_attachment(b"just some text", maintype="application", subtype="octet-stream", filename="notes.bin")
    outer.add_attachment(b'{"resourceType": "Observation", ', maintype="application", subtype="json", filename="b.json")
    outer.add_attachment(d.image("png"), maintype="image", subtype="png", disposition="inline", filename="logo.png")
    outer.add_attachment(fwd)
    r = client.post("/api/v1/ai/ingest-email?profile=v1.1", content=outer.as_bytes(),
                    headers={**H, "Content-Type": "message/rfc822"})
    body = r.json()
    assert r.status_code == 200 and body["sender_check"] == {"spf": "pass", "dkim": "pass", "dmarc": "pass"}
    assert body["skipped_attachments"] == 2  # the text file and the small inline logo
    docs = body["documents"]
    assert [x["attachment"] for x in docs] == [1, 3, 5]
    assert [x["test_name"] for x in docs[0]["result"]["labs"]] == ["Hemoglobin", "WBC"]
    assert docs[1]["error"]["error_code"] == "corrupt_file" and docs[1]["result"] is None
    assert docs[2]["result"]["medications"][0]["name"].startswith("Amox") and docs[2]["needs_review"] is False
    assert "Results attached" not in r.text and "example.org" not in json.dumps(docs)


def test_email_errors(client):
    r = client.post("/api/v1/ai/ingest-email", content=email(), headers={**H, "Content-Type": "message/rfc822"})
    assert r.status_code == 422 and r.json()["error_code"] == "no_attachments"
    r = client.post("/api/v1/ai/ingest-email", content=b"", headers={**H, "Content-Type": "message/rfc822"})
    assert r.status_code == 400
    many = email(*[(raw(HB), "application", "json", f"{i}.json") for i in range(11)])
    with pytest.raises(ServiceError) as e:
        read_email(many, max_attachments=10, min_inline_bytes=1)
    assert e.value.error_code == "too_many_files"


# ---------- WhatsApp (off by default) ----------

SECRET = "app-secret-test"


def wa_app(fixtures_dir, **kw):
    app = create_app(make_settings(fixtures_dir, whatsapp_enabled=True, whatsapp_verify_token="verify-me",
                                   whatsapp_app_secret=SECRET, whatsapp_access_token="tok",
                                   whatsapp_result_url="https://backend.example.org/wa", **kw))
    posted: list = []
    app.state.whatsapp_post = lambda url, json, headers: posted.append((url, json, headers))
    return app, posted


def wa_payload(kind: str = "document") -> dict:
    return {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
        "metadata": {"phone_number_id": "PN1"},
        "messages": [{"from": "966500000000", "id": "wamid.1", "type": kind, kind: {"id": "MEDIA1"}},
                     {"from": "966500000000", "id": "wamid.2", "type": "text", "text": {"body": "hi"}}]}}]}]}


def signed(body: bytes) -> dict:
    return {"X-Hub-Signature-256": "sha256=" + hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest(),
            "Content-Type": "application/json"}


def test_whatsapp_off_by_default(client):
    assert client.get("/webhooks/whatsapp").status_code == 404
    assert client.post("/webhooks/whatsapp", content=b"{}").status_code == 404


def test_whatsapp_verify_and_signature(fixtures_dir):
    app, posted = wa_app(fixtures_dir)
    c = TestClient(app)
    q = {"hub.mode": "subscribe", "hub.verify_token": "verify-me", "hub.challenge": "42"}
    assert c.get("/webhooks/whatsapp", params=q).text == "42"
    assert c.get("/webhooks/whatsapp", params={**q, "hub.verify_token": "no"}).status_code == 403
    body = json.dumps(wa_payload()).encode()
    assert c.post("/webhooks/whatsapp", content=body, headers={"X-Hub-Signature-256": "sha256=00"}).status_code == 401
    assert posted == []


def test_whatsapp_media_to_backend(fixtures_dir):
    app, posted = wa_app(fixtures_dir, whatsapp_reply=True)
    media_url = "https://lookaside.fbsbx.com/whatsapp_business/attachments/?mid=MEDIA1"
    net = FakeNet({("GET", "https://graph.facebook.com/v21.0/MEDIA1"): json.dumps({"url": media_url}).encode(),
                   ("GET", media_url.split("?")[0]): raw(bundle(DR, HB, WBC, ORG)),
                   ("POST", "https://graph.facebook.com/v21.0/PN1/messages"): b"{}"})
    app.state.whatsapp_http = net
    c = TestClient(app)
    body = json.dumps(wa_payload()).encode()
    assert c.post("/webhooks/whatsapp", content=body, headers=signed(body)).status_code == 200
    (url, out, headers), = posted
    assert url == "https://backend.example.org/wa" and headers == {"X-Internal-API-Key": KEY}
    assert out["wa_id"] == "966500000000" and out["message_id"] == "wamid.1"
    assert [x["test_name"] for x in out["result"]["labs"]] == ["Hemoglobin", "WBC"]
    assert net.calls[1][3] == {"Authorization": "Bearer tok"}
    reply = net.calls[2][2]
    assert reply["text"]["body"] == "Received. Open the Medical Records app to see it."  # no health content


def test_whatsapp_refuses_foreign_media_host(fixtures_dir):
    app, posted = wa_app(fixtures_dir)
    app.state.whatsapp_http = FakeNet({("GET", "https://graph.facebook.com/v21.0/MEDIA1"):
                                       json.dumps({"url": "https://evil.example.org/x"}).encode()})
    c = TestClient(app)
    body = json.dumps(wa_payload("image")).encode()
    assert c.post("/webhooks/whatsapp", content=body, headers=signed(body)).status_code == 200
    assert posted[0][1]["error"]["error_code"] == "url_not_allowed"
