"""SMART App Launch, standalone patient launch (HL7 SMART App Launch 2.x), the same for every EHR vendor.

1. /start: read the FHIR server's /.well-known/smart-configuration, make a PKCE pair and a state value, and
   build the sign-in address. The patient signs in with their portal account (MyChart, athenahealth...) and
   picks what to share.
2. /token: the EHR sends the patient back to the app's return address with a one-time code; the code, the PKCE
   verifier and (for a confidential client) a signed assertion buy an access token, a refresh token and the
   patient's id on that server.
3. /refresh: a new access token without a new sign-in (offline_access).
4. /disconnect: revoke the token where the server offers revocation; the backend deletes it either way.

The service keeps none of it: the backend holds state, verifier and tokens (encrypted), per patient.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import threading
import time
import uuid
from urllib.parse import urlencode

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from connect.directory import Provider
from connect.errors import ServiceError
from connect.http import Http, host_of

# US Core read scopes in SMART v1 form: every vendor accepts these (v2 ".rs" is not yet universal).
RESOURCES = ("Patient", "AllergyIntolerance", "Condition", "MedicationRequest", "Medication", "Observation",
             "DiagnosticReport", "DocumentReference", "Binary")  # only what the app reads
SCOPES = "openid fhirUser launch/patient offline_access " + " ".join(f"patient/{r}.read" for r in RESOURCES)
DISCOVERY_TTL = 3600.0


def b64url(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def pkce_pair() -> tuple[str, str]:
    verifier = b64url(secrets.token_bytes(48))  # 64 characters, inside RFC 7636's 43..128
    return verifier, b64url(hashlib.sha256(verifier.encode()).digest())


class Signer:
    """private_key_jwt with RS384 (what Epic requires; the others accept it too)."""

    def __init__(self, pem: str, kid: str | None) -> None:
        try:
            key = serialization.load_pem_private_key(pem.encode(), password=None)
        except (ValueError, TypeError) as e:
            raise ValueError("CONNECT_PRIVATE_KEY_PEM is not a PEM private key") from e
        if not isinstance(key, rsa.RSAPrivateKey) or key.key_size < 2048:
            raise ValueError("CONNECT_PRIVATE_KEY_PEM must be an RSA key of 2048 bits or more")
        self.key = key
        nums = key.public_key().public_numbers()
        self.jwk = {"kty": "RSA", "e": b64url(nums.e.to_bytes((nums.e.bit_length() + 7) // 8, "big")),
                    "n": b64url(nums.n.to_bytes((nums.n.bit_length() + 7) // 8, "big"))}
        thumb = b64url(hashlib.sha256(json.dumps(self.jwk, separators=(",", ":"), sort_keys=True).encode()).digest())
        self.kid = kid or thumb

    def jwks(self) -> dict:
        return {"keys": [{**self.jwk, "kid": self.kid, "alg": "RS384", "use": "sig"}]}

    def assertion(self, client_id: str, token_endpoint: str, now: float | None = None) -> str:
        now = time.time() if now is None else now
        header = {"alg": "RS384", "typ": "JWT", "kid": self.kid}
        claims = {"iss": client_id, "sub": client_id, "aud": token_endpoint, "jti": str(uuid.uuid4()),
                  "iat": int(now), "exp": int(now) + 240}  # Epic: at most 5 minutes
        signing = b64url(json.dumps(header, separators=(",", ":")).encode()) + "." + b64url(
            json.dumps(claims, separators=(",", ":")).encode())
        sig = self.key.sign(signing.encode(), padding.PKCS1v15(), hashes.SHA384())
        return signing + "." + b64url(sig)


class Smart:
    def __init__(self, http: Http, signer: Signer | None) -> None:
        self.http = http
        self.signer = signer
        self._cache: dict[str, tuple[float, dict]] = {}
        self._lock = threading.Lock()

    def discover(self, p: Provider) -> dict:
        """The server's own sign-in, token and revocation addresses (cached an hour: not patient data)."""
        with self._lock:
            hit = self._cache.get(p.fhir_base)
            if hit and time.monotonic() - hit[0] < DISCOVERY_TTL:
                return hit[1]
        r = self.http.request("GET", p.fhir_base + "/.well-known/smart-configuration",
                              headers={"Accept": "application/json"}, allowed_hosts=frozenset({p.host}),
                              max_bytes=1024 * 1024)
        try:
            conf = r.json() if r.status_code == 200 else None
        except ValueError:
            conf = None
        if not isinstance(conf, dict) or not conf.get("authorization_endpoint") or not conf.get("token_endpoint"):
            raise ServiceError("provider_error", "The health system does not publish a SMART sign-in.")
        for k in ("authorization_endpoint", "token_endpoint", "revocation_endpoint"):
            if conf.get(k):
                self.http.check(conf[k], {})  # https, public; raises otherwise
        methods = conf.get("code_challenge_methods_supported")
        if methods is not None and "S256" not in methods:
            raise ServiceError("provider_error", "The health system does not support a safe sign-in (PKCE S256).")
        with self._lock:
            self._cache[p.fhir_base] = (time.monotonic(), conf)
        return conf

    def client_auth(self, p: Provider, conf: dict, client_id: str) -> tuple[str, dict[str, str]]:
        """private_key_jwt when a key is set and the server takes it; otherwise a public client (PKCE only,
        usually no refresh token)."""
        methods = conf.get("token_endpoint_auth_methods_supported") or ["private_key_jwt"]
        if self.signer is not None and "private_key_jwt" in methods:
            return "private_key_jwt", {
                "client_assertion_type": "urn:ietf:params:oauth:client-assertion-type:jwt-bearer",
                "client_assertion": self.signer.assertion(client_id, conf["token_endpoint"])}
        return "public", {"client_id": client_id}

    def authorize_url(self, p: Provider, client_id: str, redirect_uri: str) -> dict:
        conf = self.discover(p)
        verifier, challenge = pkce_pair()
        state = b64url(secrets.token_bytes(24))
        q = {"response_type": "code", "client_id": client_id, "redirect_uri": redirect_uri, "scope": SCOPES,
             "state": state, "aud": p.fhir_base, "code_challenge": challenge, "code_challenge_method": "S256"}
        return {"authorize_url": conf["authorization_endpoint"] + ("&" if "?" in conf["authorization_endpoint"]
                                                                   else "?") + urlencode(q),
                "state": state, "code_verifier": verifier}

    def _token_call(self, p: Provider, client_id: str, form: dict[str, str], failed: str) -> tuple[dict, str]:
        conf = self.discover(p)
        how, auth = self.client_auth(p, conf, client_id)
        r = self.http.request("POST", conf["token_endpoint"], data={**form, **auth},
                              headers={"Accept": "application/json"},
                              allowed_hosts=frozenset({host_of(conf["token_endpoint"])}), max_bytes=1024 * 1024)
        try:
            body = r.json()
        except ValueError:
            body = None
        if r.status_code in (400, 401) and isinstance(body, dict):
            raise ServiceError("authorization_failed", failed)
        if r.status_code >= 500:
            raise ServiceError("provider_unavailable", "The health system's sign-in is not answering; try again "
                                                       "later.")
        if r.status_code != 200 or not isinstance(body, dict) or not body.get("access_token"):
            raise ServiceError("provider_error", "The health system gave no access token.")
        return body, how

    def exchange(self, p: Provider, client_id: str, code: str, verifier: str, redirect_uri: str) -> tuple[dict, str]:
        return self._token_call(p, client_id, {"grant_type": "authorization_code", "code": code,
                                               "redirect_uri": redirect_uri, "code_verifier": verifier},
                                "The health system did not accept the sign-in; ask the patient to connect again.")

    def refresh(self, p: Provider, client_id: str, refresh_token: str) -> tuple[dict, str]:
        return self._token_call(p, client_id, {"grant_type": "refresh_token", "refresh_token": refresh_token},
                                "The connection has ended; ask the patient to connect again.")

    def revoke(self, p: Provider, client_id: str, token: str) -> bool:
        conf = self.discover(p)
        url = conf.get("revocation_endpoint")
        if not url:
            return False
        _, auth = self.client_auth(p, conf, client_id)
        r = self.http.request("POST", url, data={"token": token, **auth}, allowed_hosts=frozenset({host_of(url)}),
                              max_bytes=64 * 1024)
        return r.status_code == 200
