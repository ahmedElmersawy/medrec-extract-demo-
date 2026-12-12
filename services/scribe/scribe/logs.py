"""Logging: ids, counts, seconds, tokens and codes only. Never audio, transcript text, names, medicines or URLs."""

from __future__ import annotations

import logging

ALLOWED_FIELDS = frozenset({
    "request_id", "method", "path", "status", "duration_ms", "error_code", "approach", "stt_provider",
    "llm_provider", "audio_bytes", "audio_seconds", "n_segments", "n_medications", "n_tests", "n_unverified",
    "n_review", "stt_ms", "llm_ms", "input_tokens", "output_tokens", "format",
})

log = logging.getLogger("scribe")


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
