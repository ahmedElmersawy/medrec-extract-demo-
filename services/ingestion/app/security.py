"""X-Internal-API-Key check (service-to-service auth). Constant-time compare; fails closed
when no key is configured."""

from __future__ import annotations

import hmac

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader

from app.config import Settings
from app.errors import ServiceError

API_KEY_HEADER = APIKeyHeader(name="X-Internal-API-Key", auto_error=False, description="Shared internal secret")


def keys_match(given: str, expected: str) -> bool:
    """Constant-time comparison (no early exit on the first differing byte or on length)."""
    return hmac.compare_digest(given.encode("utf-8"), expected.encode("utf-8"))


def require_internal_key(request: Request, given: str | None = Depends(API_KEY_HEADER)) -> None:
    settings: Settings = request.app.state.settings
    expected = settings.internal_api_key.get_secret_value() if settings.internal_api_key else ""
    # No key configured -> every request is rejected (fail closed), but compare anyway so the
    # response time does not reveal whether a key is configured.
    ok = keys_match(given or "", expected or "\x00unset")
    if not (ok and expected and given):
        raise ServiceError("unauthorized", "Missing or invalid X-Internal-API-Key.")
