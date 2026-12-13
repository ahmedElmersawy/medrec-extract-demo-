"""Structured errors. Every failure leaves the service as
`{"status": "error", "error_code", "message", "request_id"}` with the right HTTP code."""

from __future__ import annotations

from fastapi import HTTPException

# error_code -> HTTP status
STATUS: dict[str, int] = {
    "invalid_request": 400,
    "empty_file": 400,
    "url_not_allowed": 400,
    "unauthorized": 401,
    "ai_consent_required": 403,
    "not_found": 404,
    "method_not_allowed": 405,
    "file_too_large": 413,
    "too_many_pages": 413,
    "too_many_files": 413,
    "image_too_large": 413,
    "too_many_resources": 413,
    "unsupported_file_type": 415,
    "legacy_doc_unsupported": 415,
    "unsupported_combination": 415,
    "encrypted_document": 422,
    "corrupt_file": 422,
    "empty_document": 422,
    "callback_not_supported": 422,
    "invalid_health_link": 422,
    "invalid_signature": 422,
    "health_link_expired": 422,
    "passcode_required": 422,
    "qr_not_found": 422,
    "no_attachments": 422,
    "validation_error": 422,
    "internal_error": 500,
    "provider_error": 502,
    "fetch_failed": 502,
    "provider_timeout": 504,
    "fetch_timeout": 504,
}


class ServiceError(Exception):
    """A failure with a stable error code. Messages never contain document text."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.http_status = STATUS[error_code]


class BodyTooLarge(HTTPException):
    """Raised from the body-size guard while FastAPI parses the upload. It must be an
    HTTPException: FastAPI turns any other exception raised there into a generic 400."""

    error_code = "file_too_large"

    def __init__(self, limit_bytes: int) -> None:
        super().__init__(status_code=413, detail=f"Request body exceeds {limit_bytes // (1024 * 1024)} MB.")


HTTP_STATUS_CODES = {400: "invalid_request", 401: "unauthorized", 404: "not_found",
                     405: "method_not_allowed", 413: "file_too_large", 422: "validation_error"}
