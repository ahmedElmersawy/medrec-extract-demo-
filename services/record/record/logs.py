"""Logging: IDs, counts and timings only. Never test names, values, dates or medicine names."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "n_documents", "n_tests", "n_medications",
    "n_vitals", "n_review", "error_code", "n_allergies", "n_conditions", "n_entries", "n_skipped",
})

log = logging.getLogger("record")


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
