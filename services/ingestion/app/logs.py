"""Logging: IDs, timings, page counts, routes and token counts only. Never document text,
file names, URLs or extracted values."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "kind", "files", "size_bytes", "pages", "routes",
    "calls", "input_tokens", "output_tokens", "provider", "models", "needs_review", "n_labs", "n_meds",
    "error_code", "n_vitals", "media_messages", "identifiers_masked", "n_allergies", "n_conditions",
})

log = logging.getLogger("ingestion")


def setup(level: str) -> None:
    if not log.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(h)
    log.setLevel(level.upper())
    log.propagate = False


def event(name: str, **fields: object) -> None:
    bad = set(fields) - ALLOWED_FIELDS
    if bad:  # programming error: refuse to log unknown (possibly sensitive) fields
        raise ValueError(f"log field(s) not allowed: {sorted(bad)}")
    log.info("event=%s %s", name, " ".join(f"{k}={v}" for k, v in fields.items()))
