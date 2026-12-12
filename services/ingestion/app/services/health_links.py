"""SMART Health Cards (shc:/ QR codes) and SMART Health Links (shlink:/) -> ExtractionResult. No model call.

- shc:/<digits>: a signed card (JWS, ES256, DEFLATE). The signature is checked against the issuer's public keys
  (<iss>/.well-known/jwks.json). A bad signature fails closed; keys that cannot be fetched -> review flag.
  A good signature proves WHO signed, not that the signer is trusted (no issuer directory check yet).
- shlink:/<base64url>: {url, key, flag, exp}. The service asks the link's server for the files (POST manifest,
  or GET when flag has U), decrypts each (JWE, dir + A256GCM) and reads FHIR / health cards inside.
- A QR photo is decoded with OpenCV.

The link carries the decryption key: it is never logged and never echoed in errors.
"""

from __future__ import annotations

import base64
import io
import re
import time
import zlib
from collections.abc import Callable
from urllib.parse import urlencode, urlsplit

from app.config import Settings
from app.errors import ServiceError
from app.services import fhir_reader
from app.services.fetch import public_request
from app.services.result import ExtractionResult

MAX_INFLATED = 20 * 1024 * 1024
MAX_FILES = 50
SHC_RE = re.compile(r"^shc:/(\d+)$")
SHL_RE = re.compile(r"shlink:/([A-Za-z0-9_-]+)")

Requester = Callable[..., tuple[bytes, str]]  # public_request, injectable for tests


def _b64(s: str) -> bytes:
    try:
        return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
    except (ValueError, TypeError) as e:
        raise ServiceError("invalid_health_link", "The health link or card is damaged.") from e


def _inflate(b: bytes) -> bytes:
    d = zlib.decompressobj(-15)  # raw DEFLATE
    try:
        out = d.decompress(b, MAX_INFLATED)
    except zlib.error as e:
        raise ServiceError("invalid_health_link", "The health card data is damaged.") from e
    if d.unconsumed_tail:
        raise ServiceError("file_too_large", "The health card data is too large.")
    return out


def _json(b: bytes) -> dict:
    try:
        v = fhir_reader._loads(b.decode("utf-8-sig"))  # numbers stay as written ("13.50" stays "13.50")
    except (ValueError, RecursionError, UnicodeDecodeError) as e:
        raise ServiceError("invalid_health_link", "The health link or card is damaged.") from e
    if not isinstance(v, dict):
        raise ServiceError("invalid_health_link", "The health link or card is damaged.")
    return v


# ---------- SMART Health Cards ----------

def shc_to_jws(qr: str) -> str:
    m = SHC_RE.match(qr.strip())
    if not m:
        if qr.strip().startswith("shc:/") and "/" in qr.strip()[5:]:
            raise ServiceError("invalid_health_link", "Multi-part health card QR codes are not supported.")
        raise ServiceError("invalid_health_link", "The health card code is damaged.")
    digits = m.group(1)
    if len(digits) % 2:
        raise ServiceError("invalid_health_link", "The health card code is damaged.")
    return "".join(chr(int(digits[i:i + 2]) + 45) for i in range(0, len(digits), 2))


def _verify_es256(signing_input: bytes, sig: bytes, jwk: dict) -> bool:
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

    if jwk.get("kty") != "EC" or jwk.get("crv") != "P-256" or len(sig) != 64:
        return False
    try:
        x = int.from_bytes(_b64(jwk["x"]), "big")
        y = int.from_bytes(_b64(jwk["y"]), "big")
        key = ec.EllipticCurvePublicNumbers(x, y, ec.SECP256R1()).public_key()
        key.verify(encode_dss_signature(int.from_bytes(sig[:32], "big"), int.from_bytes(sig[32:], "big")),
                   signing_input, ec.ECDSA(hashes.SHA256()))
        return True
    except (InvalidSignature, KeyError, ValueError, TypeError):
        return False


def read_card(jws: str, settings: Settings, request: Requester, notes: dict) -> list[dict]:
    """One health card (compact JWS) -> its FHIR Bundle. Records signature status in `notes`."""
    parts = jws.strip().split(".")
    if len(parts) != 3:
        raise ServiceError("invalid_health_link", "The health card is damaged.")
    header = _json(_b64(parts[0]))
    body = _b64(parts[1])
    payload = _json(_inflate(body) if header.get("zip") == "DEF" else body)
    iss = payload.get("iss")
    if not isinstance(iss, str) or not iss.startswith("https://"):
        raise ServiceError("invalid_health_link", "The health card has no valid issuer.")
    status = "not_checked"
    if settings.health_card_verify:
        try:
            raw, _ = request("GET", iss.rstrip("/") + "/.well-known/jwks.json", settings, max_bytes=1024 * 1024)
            keys = [k for k in _json(raw).get("keys", []) if isinstance(k, dict) and k.get("kid") == header.get("kid")]
            ok = bool(keys) and header.get("alg") == "ES256" and \
                _verify_es256(f"{parts[0]}.{parts[1]}".encode(), _b64(parts[2]), keys[0])
            status = "verified" if ok else "invalid"
        except ServiceError:
            status = "not_checked"  # issuer keys unreachable: read it, but flag for review
    if status == "invalid":
        raise ServiceError("invalid_signature", "The health card's signature is not valid; it was not read.")
    notes.setdefault("signatures", []).append(status)
    notes.setdefault("issuers", set()).add(urlsplit(iss).hostname or "")
    bundle = (((payload.get("vc") or {}).get("credentialSubject") or {}).get("fhirBundle"))
    if not isinstance(bundle, dict) or bundle.get("resourceType") != "Bundle":
        raise ServiceError("invalid_health_link", "The health card holds no FHIR data.")
    return [bundle]


# ---------- SMART Health Links ----------

def _decrypt_jwe(jwe: str, key: bytes) -> bytes:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM

    parts = jwe.strip().split(".")
    if len(parts) != 5:
        raise ServiceError("invalid_health_link", "A linked file is damaged.")
    header = _json(_b64(parts[0]))
    if header.get("alg") != "dir" or header.get("enc") != "A256GCM" or len(key) != 32:
        raise ServiceError("invalid_health_link", "A linked file uses an unsupported encryption.")
    try:
        plain = AESGCM(key).decrypt(_b64(parts[2]), _b64(parts[3]) + _b64(parts[4]), parts[0].encode("ascii"))
    except InvalidTag as e:
        raise ServiceError("invalid_health_link", "A linked file could not be decrypted.") from e
    return _inflate(plain) if header.get("zip") == "DEF" else plain


def parse_shlink(link: str) -> dict:
    m = SHL_RE.search(link.strip())
    if not m:
        raise ServiceError("invalid_health_link", "This is not a SMART Health Link or health card.")
    p = _json(_b64(m.group(1)))
    if not isinstance(p.get("url"), str) or not isinstance(p.get("key"), str):
        raise ServiceError("invalid_health_link", "The health link is damaged.")
    return p


def read_shlink(link: str, passcode: str | None, settings: Settings, request: Requester, notes: dict) -> list[dict]:
    p = parse_shlink(link)
    key, flag = _b64(p["key"]), str(p.get("flag") or "")
    try:
        exp = float(p["exp"]) if p.get("exp") is not None else None  # numbers arrive as strings (see _json)
    except (TypeError, ValueError):
        exp = None
    if exp is not None and exp < time.time():
        raise ServiceError("health_link_expired", "The health link has expired; ask for a new one.")
    if "P" in flag and not passcode:
        raise ServiceError("passcode_required", "This health link needs its passcode.")
    cap = settings.max_file_bytes
    if "U" in flag:  # direct file
        raw, _ = request("GET", p["url"] + ("&" if "?" in p["url"] else "?") +
                         urlencode({"recipient": settings.health_link_recipient}), settings, max_bytes=cap)
        files = [{"contentType": "application/fhir+json", "jwe": raw.decode("ascii", "replace")}]
    else:
        body = {"recipient": settings.health_link_recipient, "embeddedLengthMax": cap}
        if passcode:
            body["passcode"] = passcode
        raw, _ = request("POST", p["url"], settings, json_body=body, max_bytes=cap)
        manifest = _json(raw)
        files = [f for f in manifest.get("files", []) if isinstance(f, dict)]
        if len(files) > MAX_FILES:
            raise ServiceError("too_many_resources", f"The health link has more than {MAX_FILES} files.")
    resources: list[dict] = []
    for f in files:
        jwe = f.get("jwe") or f.get("embedded")
        if not jwe and isinstance(f.get("location"), str):
            raw, _ = request("GET", f["location"], settings, max_bytes=cap)
            jwe = raw.decode("ascii", "replace")
        if not isinstance(jwe, str):
            continue
        plain = _decrypt_jwe(jwe, key)
        ctype = str(f.get("contentType", "")).lower()
        if ctype == "application/smart-health-card":
            for card in _json(plain).get("verifiableCredential", []):
                if isinstance(card, str):
                    resources += read_card(card, settings, request, notes)
        elif ctype == "application/fhir+json":
            resources += fhir_reader.parse(plain)
        else:
            notes["skipped_files"] = notes.get("skipped_files", 0) + 1  # e.g. smart-api-access
    return resources


# ---------- QR photo ----------

def decode_qr(image: bytes) -> str:
    import cv2
    import numpy as np
    from PIL import Image, ImageOps

    try:
        with Image.open(io.BytesIO(image)) as im:
            im = ImageOps.exif_transpose(im).convert("L")
            im.thumbnail((2000, 2000))
            arr = np.asarray(im)
    except Exception as e:
        raise ServiceError("corrupt_file", "The QR photo could not be opened.") from e
    # The Aruco-based detector reads the dense QR codes health cards use; the classic one is a fallback.
    otsu = cv2.threshold(arr, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    for det in (cv2.QRCodeDetectorAruco(), cv2.QRCodeDetector()):
        for a in (arr, otsu):
            text, _, _ = det.detectAndDecode(a)
            if text:
                return text
    raise ServiceError("qr_not_found", "No readable QR code was found in the photo.")


# ---------- entry point ----------

def read_health_link(link: str, passcode: str | None, settings: Settings,
                     request: Requester = public_request) -> ExtractionResult:
    link = link.strip()
    notes: dict = {}
    if link.startswith("shc:/"):
        resources, reason = read_card(shc_to_jws(link), settings, request, notes), "smart_health_card"
    elif link.count(".") == 2 and link.startswith("ey"):  # a bare health-card JWS
        resources, reason = read_card(link, settings, request, notes), "smart_health_card"
    else:
        resources, reason = read_shlink(link, passcode, settings, request, notes), "smart_health_link"
    if not resources:
        raise ServiceError("empty_document", "The health link holds no FHIR data to read.")
    result = fhir_reader.read_resources(resources, max_resources=settings.max_fhir_resources,
                                        branch="health_link", reason=reason)
    sigs = notes.get("signatures", [])
    if "not_checked" in sigs:
        result.review_reasons.append("health_card_signature_not_checked")
    if sigs and all(s == "verified" for s in sigs):
        result.warnings.append("health_card: signature verified for " + ", ".join(sorted(notes["issuers"])) +
                               " (the issuer is not checked against a trusted list)")
    if notes.get("skipped_files"):
        result.warnings.append(f"health_link: {notes['skipped_files']} linked file(s) of another kind not read")
    return result
