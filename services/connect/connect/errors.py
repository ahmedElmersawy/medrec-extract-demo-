"""Structured errors: `{"status": "error", "error_code", "message", "request_id"}`.

Messages never carry tokens, codes, patient ids or record content."""

from __future__ import annotations

STATUS: dict[str, int] = {
    "invalid_request": 400,
    "redirect_not_allowed": 400,
    "unauthorized": 401,
    "consent_required": 403,
    "not_found": 404,
    "unknown_provider": 404,
    "method_not_allowed": 405,
    "request_too_large": 413,
    "attachment_too_large": 413,
    "validation_error": 422,
    "provider_not_configured": 422,
    "authorization_failed": 422,  # the EHR refused the code or the refresh token: the patient signs in again
    "token_expired": 422,  # the EHR refused the access token: refresh it, then retry
    "access_denied": 422,  # the EHR refused a read the patient did not allow
    "internal_error": 500,
    "provider_error": 502,  # the EHR answered with an error or something that is not FHIR
    "provider_unavailable": 503,  # the EHR did not answer in time: retry later
}

HTTP_STATUS_CODES = {400: "invalid_request", 401: "unauthorized", 404: "not_found",
                     405: "method_not_allowed", 413: "request_too_large", 422: "validation_error"}


class ServiceError(Exception):
    """A failure with a stable error code."""

    def __init__(self, error_code: str, message: str) -> None:
        super().__init__(message)
        self.error_code = error_code
        self.message = message
        self.http_status = STATUS[error_code]
