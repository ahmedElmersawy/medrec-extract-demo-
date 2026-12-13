"""Structured errors: `{"status": "error", "error_code", "message", "request_id"}`. Messages never carry audio,
transcript text or URLs."""

from __future__ import annotations

STATUS: dict[str, int] = {
    "invalid_request": 400,
    "url_not_allowed": 400,
    "unauthorized": 401,
    "ai_consent_required": 403,
    "not_found": 404,
    "method_not_allowed": 405,
    "file_too_large": 413,
    "request_too_large": 413,
    "audio_too_long": 413,
    "unsupported_media_type": 415,
    "validation_error": 422,
    "empty_file": 422,
    "consent_required": 422,
    "no_speech": 422,
    "internal_error": 500,
    "provider_error": 502,
    "fetch_failed": 502,
    "provider_not_configured": 503,
    "provider_timeout": 504,
    "fetch_timeout": 504,
}

HTTP_STATUS_CODES = {400: "invalid_request", 401: "unauthorized", 404: "not_found",
                     405: "method_not_allowed", 413: "request_too_large", 422: "validation_error"}


class ServiceError(Exception):
    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.http_status = STATUS[error_code]
