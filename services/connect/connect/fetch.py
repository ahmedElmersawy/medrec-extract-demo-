"""Read a connected patient's US Core data and cut it into dated pieces Layer 0 already reads.

Layer 0's FHIR reader gives one date to a whole bundle, so a hospital record spanning years is split:
- one document per lab or imaging report (the DiagnosticReport with its results);
- lab results that belong to no report, one document per day;
- vital signs, one document per day;
- one summary document: allergies, conditions, medicines.
Each document is a small FHIR Bundle the backend sends to the ingestion service like any FHIR file. Its
document_id is stable, so a later fetch of the same data replaces it instead of adding a copy.
Clinical notes, discharge letters and report PDFs (DocumentReference, DiagnosticReport.presentedForm) are
listed as attachments; the backend downloads each with /attachment and sends it to ingestion as a file.
The Patient resource (name, address, identifiers) is never returned.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
from collections import defaultdict
from urllib.parse import urlencode, urljoin

from connect.directory import Provider
from connect.errors import ServiceError
from connect.http import Http

LAB = "laboratory"
VITALS = "vital-signs"
DATED = {"Observation": "date", "DiagnosticReport": "date", "DocumentReference": "date"}
# Files Layer 0 reads today. Notes in HTML, RTF, plain text or C-CDA XML are listed too (layer0_reads false):
# the backend keeps them for the patient to open; reading them is a later step.
LAYER0_TYPES = ("application/pdf", "image/jpeg", "image/png", "image/tiff", "image/heic", "image/webp")
OTHER_TYPES = ("text/plain", "text/html", "text/rtf", "application/rtf", "application/xml", "text/xml",
               "application/hl7-v3+xml")


def searches(patient: str) -> list[tuple[str, dict[str, str]]]:
    return [
        ("AllergyIntolerance", {"patient": patient}),
        ("Condition", {"patient": patient}),
        ("MedicationRequest", {"patient": patient, "_include": "MedicationRequest:medication"}),
        ("Observation", {"patient": patient, "category": LAB}),
        ("Observation", {"patient": patient, "category": VITALS}),
        ("DiagnosticReport", {"patient": patient}),
        ("DocumentReference", {"patient": patient}),
    ]


def _day(r: dict) -> str | None:
    for k in ("effectiveDateTime", "issued", "date", "authoredOn", "recordedDate", "onsetDateTime"):
        v = r.get(k)
        if isinstance(v, str) and re.match(r"\d{4}-\d{2}-\d{2}", v):
            return v[:10]
    per = r.get("effectivePeriod") or r.get("period") or (r.get("context") or {}).get("period")
    if isinstance(per, dict) and isinstance(per.get("start"), str) and re.match(r"\d{4}-\d{2}-\d{2}", per["start"]):
        return per["start"][:10]
    return None


def _codes(r: dict, key: str = "category") -> set[str]:
    out: set[str] = set()
    cats = r.get(key)
    for cc in cats if isinstance(cats, list) else [cats] if isinstance(cats, dict) else []:
        for c in (cc or {}).get("coding") or []:
            if c.get("code"):
                out.add(str(c["code"]).lower())
    return out


def _text(cc: object) -> str | None:
    if isinstance(cc, dict):
        if cc.get("text"):
            return str(cc["text"])[:120]
        for c in cc.get("coding") or []:
            if c.get("display"):
                return str(c["display"])[:120]
    if isinstance(cc, list) and cc:
        return _text(cc[0])
    return None


def _ref_key(ref: object) -> str | None:
    """'Observation/123' from a reference, relative or absolute."""
    if isinstance(ref, dict):
        ref = ref.get("reference")
    if not isinstance(ref, str):
        return None
    m = re.search(r"([A-Za-z]+/[A-Za-z0-9\-.]{1,64})(/_history/[^/]+)?$", ref)
    return m.group(1) if m else None


def _doc_id(pid: str, kind: str, key: str) -> str:
    return f"{pid}.{kind}.{hashlib.sha256(key.encode()).hexdigest()[:16]}"


def _bundle(resources: list[dict]) -> dict:
    return {"resourceType": "Bundle", "type": "collection", "entry": [{"resource": r} for r in resources]}


class Reader:
    def __init__(self, http: Http, max_pages: int, max_resources: int) -> None:
        self.http = http
        self.max_pages = max_pages
        self.max_resources = max_resources

    def _get(self, p: Provider, url: str, token: str) -> dict | None:
        r = self.http.request("GET", url, headers={"Authorization": f"Bearer {token}",
                                                    "Accept": "application/fhir+json"},
                              allowed_hosts=frozenset({p.host}))
        if r.status_code == 401:
            raise ServiceError("token_expired", "The health system did not accept the access token; refresh it "
                                                "and try again.")
        if r.status_code in (400, 403, 404, 405, 422, 501):
            return None  # not shared by the patient, or this server does not offer this search
        if r.status_code >= 500 or r.status_code == 429:
            raise ServiceError("provider_unavailable", "The health system is busy; try again later.")
        try:
            body = r.json()
        except ValueError as e:
            raise ServiceError("provider_error", "The health system did not answer with FHIR.") from e
        if not isinstance(body, dict):
            raise ServiceError("provider_error", "The health system did not answer with FHIR.")
        return body

    def read(self, p: Provider, token: str, patient: str, since: str | None) -> tuple[list[dict], list[str], int]:
        """All the patient's resources (no Patient), the searches skipped, and pages read."""
        out: list[dict] = []
        seen: set[str] = set()
        skipped: list[str] = []
        pages = 0
        for rtype, params in searches(patient):
            q = dict(params)
            if since and rtype in DATED:
                q[DATED[rtype]] = f"ge{since}"
            url = f"{p.fhir_base}/{rtype}?{urlencode(q)}"
            body = self._get(p, url, token)
            if body is None and since and rtype in DATED:  # the date filter is not supported: read all
                body = self._get(p, f"{p.fhir_base}/{rtype}?{urlencode(params)}", token)
            if body is None:
                skipped.append(rtype + (f" ({params['category']})" if "category" in params else ""))
                continue
            n = 0
            while body is not None:
                pages += 1
                for e in body.get("entry") or []:
                    r = (e or {}).get("resource") or {}
                    rt = r.get("resourceType")
                    if not rt or rt in ("OperationOutcome", "Patient", "Bundle"):
                        continue
                    key = f"{rt}/{r.get('id') or hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()}"
                    if key in seen:
                        continue
                    if since and rt in DATED and (_day(r) or "9999") < since:
                        continue  # read without the filter: keep only the new ones
                    seen.add(key)
                    out.append(r)
                    if len(out) >= self.max_resources:
                        skipped.append("more (the record is larger than one fetch; fetch again with since)")
                        return out, skipped, pages
                nxt = next((ln.get("url") for ln in body.get("link") or [] if ln.get("relation") == "next"), None)
                n += 1
                if not nxt or n >= self.max_pages:
                    break
                body = self._get(p, urljoin(p.fhir_base + "/", nxt), token)
        return out, skipped, pages

    def attachment(self, p: Provider, token: str, url: str, content_type: str | None,
                   max_bytes: int) -> tuple[bytes, str]:
        url = urljoin(p.fhir_base + "/", url)
        accept = f"{content_type}, application/fhir+json;q=0.5" if content_type else "*/*"
        r = self.http.request("GET", url, headers={"Authorization": f"Bearer {token}", "Accept": accept},
                              allowed_hosts=frozenset({p.host}), max_bytes=max_bytes * 2)
        if r.status_code == 401:
            raise ServiceError("token_expired", "The health system did not accept the access token; refresh it "
                                                "and try again.")
        if r.status_code in (403, 404):
            raise ServiceError("access_denied", "The health system did not share this file.")
        if r.status_code != 200:
            raise ServiceError("provider_unavailable" if r.status_code >= 500 else "provider_error",
                               "The health system did not send the file.")
        ctype = (r.headers.get("content-type") or "application/octet-stream").split(";")[0].strip().lower()
        data = r.content
        if ctype in ("application/fhir+json", "application/json"):  # a FHIR Binary resource: data inside
            try:
                res = json.loads(data)
                data = base64.b64decode(res["data"], validate=False)
                ctype = str(res.get("contentType") or content_type or "application/octet-stream").lower()
            except (ValueError, KeyError, TypeError) as e:
                raise ServiceError("provider_error", "The health system sent a file that could not be read.") from e
        if len(data) > max_bytes:
            raise ServiceError("attachment_too_large", "The file is larger than the limit.")
        return data, ctype


def group(p: Provider, resources: list[dict]) -> tuple[list[dict], list[dict]]:
    """Resources -> (documents, attachments)."""
    by_key = {f"{r['resourceType']}/{r.get('id')}": r for r in resources if r.get("id")}
    used: set[str] = set()
    docs: list[dict] = []
    attachments: list[dict] = []

    def attach(owner: dict, att: dict, title: str | None, date: str | None) -> None:
        ctype = str(att.get("contentType") or "").split(";")[0].lower()
        url = att.get("url")
        if not url or (ctype and ctype not in LAYER0_TYPES + OTHER_TYPES):
            return
        key = f"{owner['resourceType']}/{owner.get('id')}/{url}"
        attachments.append({"attachment_id": _doc_id(p.provider_id, "file", key), "url": url,
                            "content_type": ctype or None, "layer0_reads": ctype in LAYER0_TYPES,
                            "title": title, "date": date,
                            "size": att.get("size") if isinstance(att.get("size"), int) else None})

    for dr in (r for r in resources if r.get("resourceType") == "DiagnosticReport"):
        if dr.get("status") == "entered-in-error":
            continue
        results = [by_key[k] for k in (_ref_key(x) for x in dr.get("result") or []) if k in by_key]
        for f in dr.get("presentedForm") or []:
            attach(dr, f, _text(dr.get("code")), _day(dr))
        if not results and not dr.get("conclusion"):
            continue
        used |= {f"Observation/{o.get('id')}" for o in results}
        title = _text(dr.get("code")) or "Report"
        docs.append({"document_id": _doc_id(p.provider_id, "report", f"DiagnosticReport/{dr.get('id')}"),
                     "kind": "report", "title": title, "date": _day(dr), "bundle": _bundle([dr, *results])})

    labs: dict[str | None, list[dict]] = defaultdict(list)
    vitals: dict[str | None, list[dict]] = defaultdict(list)
    for o in resources:
        if o.get("resourceType") != "Observation" or f"Observation/{o.get('id')}" in used:
            continue
        cats = _codes(o)
        if VITALS in cats:
            vitals[_day(o)].append(o)
        elif LAB in cats:
            labs[_day(o)].append(o)
    for kind, groups, title in (("lab_results", labs, "Lab results"), ("vital_signs", vitals, "Vital signs")):
        for day, obs in sorted(groups.items(), key=lambda x: x[0] or ""):
            docs.append({"document_id": _doc_id(p.provider_id, kind, day or "undated"), "kind": kind,
                         "title": title, "date": day, "bundle": _bundle(obs)})

    summary = [r for r in resources if r.get("resourceType") in ("AllergyIntolerance", "Condition",
                                                                  "MedicationRequest", "Medication")]
    if any(r.get("resourceType") != "Medication" for r in summary):
        docs.append({"document_id": _doc_id(p.provider_id, "summary", "summary"), "kind": "summary",
                     "title": "Allergies, conditions and medicines", "date": None, "bundle": _bundle(summary)})

    for d in (r for r in resources if r.get("resourceType") == "DocumentReference"):
        if d.get("status") == "entered-in-error":
            continue
        for c in d.get("content") or []:
            attach(d, (c or {}).get("attachment") or {}, _text(d.get("type")) or d.get("description"), _day(d))
    docs.sort(key=lambda x: (x["date"] or "", x["kind"]))
    attachments.sort(key=lambda x: x["date"] or "")
    return docs, attachments
