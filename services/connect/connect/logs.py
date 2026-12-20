"""Logging: ids, counts and timings only. Never tokens, codes, patient ids, URLs with queries or record content."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "error_code", "vendor", "provider_id",
    "n_resources", "n_documents", "n_attachments", "n_pages", "n_skipped", "n_results", "bytes",
    "has_refresh_token", "client_auth",
})

log = logging.getLogger("connect")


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
