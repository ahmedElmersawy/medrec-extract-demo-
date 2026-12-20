"""A fake EHR (made-up patient) and a client wired to it."""

from __future__ import annotations

import gzip
import json
from functools import lru_cache
from pathlib import Path

import httpx
from connect.config import Settings
from connect.main import create_app
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

KEY = "k" * 40
RED = "https://app.example.com/connect/callback"
H = {"X-Internal-API-Key": KEY, "X-Patient-Consent": "store"}
BASE = "https://fhir.hospital.example/api/FHIR/R4"
AUTH = "https://fhir.hospital.example/oauth2/authorize"
TOKEN = "https://fhir.hospital.example/oauth2/token"
REVOKE = "https://fhir.hospital.example/oauth2/revoke"
PID = "epic-0123456789ab"
PATIENT = "eX1.pat-77"
ACCESS = "access-token-SECRET-123"
REFRESH = "refresh-token-SECRET-456"


@lru_cache(maxsize=1)
def pem() -> str:
    k = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return k.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                           serialization.NoEncryption()).decode()


def directory_file(tmp: Path, base: str = BASE) -> str:
    data = {"version": 1, "built": "2026-12-18", "providers": [
        {"id": PID, "vendor": "epic", "name": "Example Health", "fhir_base": base, "states": ["MA"],
         "places": [["Example General Hospital", "Boston", "MA"], ["Example Kids Clinic", "Salem", "MA"]]}]}
    p = tmp / "dir.json.gz"
    p.write_bytes(gzip.compress(json.dumps(data).encode()))
    return str(p)


def client(tmp: Path, *, key: bool = True, resolver=None, **kw) -> TestClient:
    s = Settings(_env_file=None, internal_api_key=KEY, connect_redirect_uris=RED,
                 connect_directory_path=directory_file(tmp), connect_epic_client_id="epic-client-1",
                 connect_private_key_pem=pem() if key else None, **kw)
    return TestClient(create_app(s, resolver=resolver or (lambda host: ["93.184.216.34"])))


def smart_config(**extra) -> dict:
    return {"authorization_endpoint": AUTH, "token_endpoint": TOKEN, "revocation_endpoint": REVOKE,
            "code_challenge_methods_supported": ["S256"],
            "token_endpoint_auth_methods_supported": ["private_key_jwt", "client_secret_basic"],
            "capabilities": ["launch-standalone", "client-confidential-asymmetric", "permission-offline"], **extra}


def searchset(*resources: dict, next_url: str | None = None) -> dict:
    b = {"resourceType": "Bundle", "type": "searchset",
         "entry": [{"resource": r, "search": {"mode": "match"}} for r in resources]}
    if next_url:
        b["link"] = [{"relation": "next", "url": next_url}]
    return b


def obs(oid: str, code: str, value: float, unit: str, day: str, category: str = "laboratory") -> dict:
    return {"resourceType": "Observation", "id": oid, "status": "final",
            "category": [{"coding": [{"system": "http://terminology.hl7.org/CodeSystem/observation-category",
                                      "code": category}]}],
            "code": {"text": code}, "effectiveDateTime": f"{day}T08:00:00Z",
            "valueQuantity": {"value": value, "unit": unit}, "subject": {"reference": f"Patient/{PATIENT}"}}


PATIENT_RES = {"resourceType": "Patient", "id": PATIENT, "name": [{"family": "Madeup", "given": ["Pat"]}]}
HB1 = obs("hb1", "Hemoglobin", 13.1, "g/dL", "2026-03-02")
WBC1 = obs("wbc1", "WBC", 6.2, "10*3/uL", "2026-03-02")
A1C = obs("a1c", "Hemoglobin A1c", 6.1, "%", "2026-05-10")
BP = obs("bp1", "Heart rate", 72, "/min", "2026-05-10", "vital-signs")
DR = {"resourceType": "DiagnosticReport", "id": "dr1", "status": "final", "code": {"text": "CBC"},
      "category": [{"coding": [{"code": "LAB"}]}], "effectiveDateTime": "2026-03-02T08:00:00Z",
      "result": [{"reference": "Observation/hb1"}, {"reference": f"{BASE}/Observation/wbc1"}],
      "presentedForm": [{"contentType": "application/pdf", "url": "Binary/pdf-cbc"}]}
ALLERGY = {"resourceType": "AllergyIntolerance", "id": "al1", "code": {"text": "Penicillin"},
           "clinicalStatus": {"coding": [{"code": "active"}]}}
CONDITION = {"resourceType": "Condition", "id": "c1", "code": {"text": "Asthma"},
             "clinicalStatus": {"coding": [{"code": "active"}]}}
MED = {"resourceType": "MedicationRequest", "id": "m1", "status": "active", "authoredOn": "2026-01-05",
       "medicationCodeableConcept": {"text": "Albuterol inhaler"},
       "dosageInstruction": [{"text": "2 puffs as needed"}]}
NOTE = {"resourceType": "DocumentReference", "id": "n1", "status": "current", "type": {"text": "Discharge summary"},
        "date": "2026-05-11T10:00:00Z",
        "content": [{"attachment": {"contentType": "text/html", "url": "Binary/note-html"}},
                    {"attachment": {"contentType": "application/pdf", "url": f"{BASE}/Binary/note-pdf",
                                    "size": 1234}}]}


def mount_ehr(router, *, labs_page2: bool = True) -> None:
    """A whole fake hospital on `router` (a respx router)."""
    router.get(f"{BASE}/.well-known/smart-configuration").mock(return_value=httpx.Response(200, json=smart_config()))
    router.get(f"{BASE}/AllergyIntolerance").mock(return_value=httpx.Response(200, json=searchset(ALLERGY)))
    router.get(f"{BASE}/Condition").mock(return_value=httpx.Response(200, json=searchset(CONDITION)))
    router.get(f"{BASE}/MedicationRequest").mock(return_value=httpx.Response(200, json=searchset(MED, PATIENT_RES)))

    def observations(request: httpx.Request) -> httpx.Response:
        cat = request.url.params.get("category")
        if cat == "vital-signs":
            return httpx.Response(200, json=searchset(BP))
        if request.url.params.get("page") == "2":
            return httpx.Response(200, json=searchset(A1C))
        return httpx.Response(200, json=searchset(HB1, WBC1, next_url=f"{BASE}/Observation?page=2&category="
                                                                       "laboratory" if labs_page2 else None))

    router.get(f"{BASE}/Observation").mock(side_effect=observations)
    router.get(f"{BASE}/DiagnosticReport").mock(return_value=httpx.Response(200, json=searchset(DR)))
    router.get(f"{BASE}/DocumentReference").mock(return_value=httpx.Response(403, json={
        "resourceType": "OperationOutcome"}))
