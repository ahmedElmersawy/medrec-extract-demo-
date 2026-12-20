"""Build the hospital list for the connect service from the EHR vendors' public endpoint files.

    uv run python tools/build_connect_directory.py [out.json.gz]      (default: build/connect_directory.json.gz)

Reads each vendor's published list (HL7 SMART "user-access brands" bundles, or the older Organization +
Endpoint bundles) and writes one small file: per FHIR server, the health system's name, the states it serves and
its facilities (name, city, state) so patients can find it by the name they know. Public data only, no patients.
Run it at each release (the lists change weekly) and point CONNECT_DIRECTORY_PATH at the result.
Add a vendor by adding its list to SOURCES; athenahealth needs none (one server for all practices).
"""

from __future__ import annotations

import datetime as dt
import gzip
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "services" / "connect"))
from connect.directory import provider_id

ORACLE = "https://raw.githubusercontent.com/oracle-samples/ignite-endpoints/main/oracle_health_fhir_endpoints/"
SOURCES = [
    ("epic", "https://open.epic.com/Endpoints/Brands"),
    ("oracle", ORACLE + "millennium_patient_r4_endpoints.json"),
    ("oracle", ORACLE + "soarian_patient_r4_endpoints.json"),
]
MAX_PLACES = 1500
SKIP_WORDS = ("sandbox", "test ", "demo ")


def fetch(url: str) -> dict:
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": "directory-builder"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())


def _addr(o: dict) -> tuple[str, str]:
    for a in o.get("address") or []:
        if a.get("city") or a.get("state"):
            return (a.get("city") or "").title(), (a.get("state") or "").upper()[:2]
    return "", ""


def rows_from_bundle(vendor: str, bundle: dict) -> list[dict]:
    """Organizations with an endpoint are the brands a patient picks; Organizations partOf a brand are its
    facilities. One row per FHIR server address."""
    entries = [e for e in bundle.get("entry") or [] if isinstance(e, dict) and isinstance(e.get("resource"), dict)]
    ends: dict[str, str] = {}
    orgs: dict[str, dict] = {}
    for e in entries:
        r = e["resource"]
        keys = {e.get("fullUrl") or "", f"{r['resourceType']}/{r.get('id')}", f"urn:uuid:{r.get('id')}"}
        if r["resourceType"] == "Endpoint" and r.get("status", "active") == "active" and r.get("address"):
            for k in keys:
                ends[k] = r["address"].rstrip("/")
        elif r["resourceType"] == "Organization" and r.get("active", True):
            for k in keys:
                orgs[k] = r
    facilities: dict[str, list[dict]] = defaultdict(list)
    for e in entries:
        r = e["resource"]
        if r["resourceType"] == "Organization" and r.get("partOf"):
            facilities[r["partOf"].get("reference", "")].append(r)
    by_base: dict[str, dict] = {}
    for key, o in orgs.items():
        if not key.startswith(("urn:uuid:", "Organization/")) or key.startswith("Organization/") and \
                f"urn:uuid:{o.get('id')}" in orgs:
            continue
        for ref in o.get("endpoint") or []:
            base = ends.get(ref.get("reference", ""))
            if not base or not base.startswith("https://"):
                continue
            name = (o.get("name") or "").strip()
            if not name or any(w in name.lower() + " " for w in SKIP_WORDS):
                continue
            row = by_base.setdefault(base, {"id": provider_id(vendor, base), "vendor": vendor, "name": name,
                                            "fhir_base": base, "states": set(), "places": []})
            city, state = _addr(o)
            if state:
                row["states"].add(state)
            if name != row["name"]:
                row["places"].append([name, city, state])
            for f in facilities.get(f"urn:uuid:{o.get('id')}", []) + facilities.get(f"Organization/{o.get('id')}",
                                                                                     []):
                c, s = _addr(f)
                if s:
                    row["states"].add(s)
                if len(row["places"]) < MAX_PLACES and f.get("name"):
                    row["places"].append([f["name"].strip(), c, s])
    out = []
    for row in by_base.values():
        seen, places = set(), []
        for p in row["places"]:
            k = (p[0].lower(), p[1].lower())
            if k not in seen and p[0].lower() != row["name"].lower():
                seen.add(k)
                places.append(p)
        out.append({**row, "states": sorted(row["states"]), "places": places})
    return out


def main() -> int:
    out_path = Path(sys.argv[1] if len(sys.argv) > 1 else "build/connect_directory.json.gz")
    providers: list[dict] = []
    for vendor, url in SOURCES:
        rows = rows_from_bundle(vendor, fetch(url))
        print(f"{vendor}: {len(rows)} servers from {url}")
        providers += rows
    data = {"version": 1, "built": dt.date.today().isoformat(), "sources": [u for _, u in SOURCES],
            "providers": sorted(providers, key=lambda r: (r["vendor"], r["name"].lower()))}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0))
    print(f"{len(providers)} servers, {sum(len(p['places']) for p in providers)} facilities -> {out_path} "
          f"({out_path.stat().st_size // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
