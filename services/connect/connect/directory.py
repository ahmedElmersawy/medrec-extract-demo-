"""Which hospitals and practices a patient can connect, and where each one's FHIR server is.

The list comes from the vendors' public endpoint files (Epic's user-access brands bundle, Oracle Health's
Millennium and Soarian patient endpoint lists...), squeezed by tools/build_connect_directory.py into one small
file: one row per sign-in address with the facility names patients know it by. Nothing here is about patients.

The directory is also the allowlist: the service only ever talks to a FHIR server that is on it.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

VENDOR_NAMES = {
    "epic": "Epic (MyChart)",
    "oracle": "Oracle Health (Cerner)",
    "athena": "athenahealth",
    "meditech": "MEDITECH",
    "nextgen": "NextGen",
    "eclinicalworks": "eClinicalWorks (healow)",
    "veradigm": "Veradigm (Allscripts)",
    "smart_sandbox": "SMART test server",
}


@dataclass(frozen=True)
class Provider:
    provider_id: str
    name: str
    vendor: str
    fhir_base: str
    states: tuple[str, ...] = ()
    places: tuple[tuple[str, str, str], ...] = ()  # (facility name, city, state)
    test_only: bool = False  # made-up patients only; never offered in production
    _search: str = field(default="", compare=False, repr=False)

    @property
    def host(self) -> str:
        return (urlsplit(self.fhir_base).hostname or "").lower()


def provider_id(vendor: str, fhir_base: str) -> str:
    """Stable across rebuilds of the list: the vendor plus a short hash of the server address."""
    return f"{vendor}-" + hashlib.sha256(fhir_base.rstrip("/").lower().encode()).hexdigest()[:12]


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.replace("\u2019", "").replace("'", "")).encode("ascii", "ignore")
    t = t.decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def _words_match(words: list[str], text: str) -> bool:
    """Every query word is a whole word of the text, except the last, which may be the start of one (the patient
    is still typing): 'mass gen' finds 'Mass General'; 'san jose' does not find 'Joseph Santiesteban'."""
    *full, last = words
    return all(re.search(rf"(?:^| ){re.escape(w)}(?: |$)", text) for w in full) and bool(
        re.search(rf"(?:^| ){re.escape(last)}", text))


def _make(vendor: str, name: str, fhir_base: str, states=(), places=(), test_only=False, pid: str | None = None):
    base = fhir_base.rstrip("/")
    text = " ".join([norm(name)] + [norm(p[0]) + " " + norm(p[1]) for p in places])
    return Provider(pid or provider_id(vendor, base), name, vendor, base, tuple(states),
                    tuple(tuple(p) for p in places), test_only, text)  # type: ignore[arg-type]


# Always offered: athenahealth has one FHIR server for every practice on athenaOne (the patient picks their
# practice when they sign in), so it needs no list.
BUILT_IN = [
    _make("athena", "athenahealth: practices on athenaOne", "https://api.platform.athenahealth.com/fhir/r4",
          pid="athena-all"),
]
# Test servers with made-up patients: development and staging only.
TEST_SERVERS = [
    _make("smart_sandbox", "SMART test hospital (made-up patients)", "https://launch.smarthealthit.org/v/r4/sim/WzNd/fhir",  # WzNd = [3]: the sandbox needs launch options in its address; 3 = patient sign-in
          test_only=True, pid="test-smart"),
    _make("epic", "Epic test hospital (made-up patients)",
          "https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4", test_only=True, pid="test-epic"),
    _make("oracle", "Oracle Health test hospital (made-up patients)",
          "https://fhir-myrecord.cerner.com/r4/ec2458f2-1e24-41c8-b71b-0e701af7583d", test_only=True,
          pid="test-oracle"),
]


class Directory:
    def __init__(self, providers: list[Provider], built: str | None = None) -> None:
        self.providers = {p.provider_id: p for p in providers}
        self.built = built
        self.hosts = frozenset(p.host for p in providers)

    @classmethod
    def load(cls, path: str | None, *, include_test: bool) -> Directory:
        rows: list[Provider] = list(BUILT_IN) + (list(TEST_SERVERS) if include_test else [])
        built = None
        if path:
            raw = Path(path).read_bytes()
            data = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
            built = data.get("built")
            for r in data["providers"]:
                rows.append(_make(r["vendor"], r["name"], r["fhir_base"], r.get("states", ()),
                                  [tuple(p) for p in r.get("places", ())], pid=r.get("id")))
        seen: dict[str, Provider] = {}
        for p in rows:
            seen.setdefault(p.provider_id, p)
        return cls(list(seen.values()), built)

    def get(self, pid: str) -> Provider | None:
        return self.providers.get(pid)

    def search(self, q: str, *, state: str | None = None, vendor: str | None = None,
               limit: int = 20) -> list[tuple[Provider, str | None]]:
        """Every word of the query must appear in the name or in one facility name. Best matches first:
        test servers, then name starts with the query, then name contains it, then a facility matches."""
        words = norm(q).split()
        st = (state or "").upper() or None
        out: list[tuple[int, str, Provider, str | None]] = []
        for p in self.providers.values():
            if vendor and p.vendor != vendor:
                continue
            if st and p.states and st not in p.states:
                continue
            name = norm(p.name)
            if words and not _words_match(words, p._search):
                continue
            matched = None
            if not words or name.startswith(" ".join(words)):
                rank = 1
            elif _words_match(words, name):
                rank = 2
            else:
                rank = 3
                for place in p.places:
                    t = norm(place[0]) + " " + norm(place[1])
                    if _words_match(words, t):
                        matched = ", ".join(x for x in place if x)
                        break
                if matched is None:
                    continue  # the words are spread over several facilities: not a real match
            out.append((0 if p.test_only else rank, name, p, matched))
        out.sort(key=lambda x: (x[0], x[1]))
        return [(p, m) for _, _, p, m in out[:limit]]
