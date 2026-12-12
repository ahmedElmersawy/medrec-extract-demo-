"""Logging: IDs, counts, timings and token counts only. Never test names, values, or any AI text."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "provider", "model", "language",
    "n_labs", "n_meds", "n_explained", "n_rejected", "input_tokens", "output_tokens", "error_code", "reason",
})

log = logging.getLogger("translator")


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
