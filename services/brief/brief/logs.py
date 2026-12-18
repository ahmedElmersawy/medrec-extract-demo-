"""Logging: IDs, counts and timings only. Never names, values, dates, medicines or anything the patient typed."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "n_documents", "n_results", "n_medicines",
    "n_vitals", "n_visits", "n_checks", "n_pages", "language", "translated", "error_code", "window_days",
    "n_suggested", "n_suggested_ai", "suggest_source", "stage",
})

log = logging.getLogger("brief")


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
