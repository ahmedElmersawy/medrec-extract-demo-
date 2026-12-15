"""Structured errors: `{"status": "error", "error_code", "message", "request_id"}`."""

from __future__ import annotations

STATUS: dict[str, int] = {
    "invalid_request": 400,
    "unauthorized": 401,
    "ai_consent_required": 403,
    "not_found": 404,
    "method_not_allowed": 405,
    "request_too_large": 413,
    "too_many_items": 413,
    "validation_error": 422,
    "internal_error": 500,
    "embedding_failed": 502,
}

HTTP_STATUS_CODES = {400: "invalid_request", 401: "unauthorized", 404: "not_found",
                     405: "method_not_allowed", 413: "request_too_large", 422: "validation_error"}


class ServiceError(Exception):
    """A failure with a stable error code. Messages never contain medical data."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.http_status = STATUS[error_code]


class ProviderFailed(Exception):
    """The model call failed. Not an HTTP error: the assistant still answers, with a fixed sentence."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason
