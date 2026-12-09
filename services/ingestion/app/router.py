"""API routes. Both ingestion endpoints call the same `process_document_pipeline`."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Query, Request, Response, UploadFile

from app.errors import ServiceError
from app.pipeline import process_document_pipeline
from app.schemas import ErrorResponse, IngestDocumentRequest, IngestResponse, IngestResponseV1, Profile
from app.security import require_internal_key
from app.services.fetch import fetch_bytes

ERRORS = {code: {"model": ErrorResponse} for code in (400, 401, 413, 415, 422, 500, 502, 504)}

api = APIRouter(prefix="/api/v1/ai", tags=["ingestion"], dependencies=[Depends(require_internal_key)])


def _run(request: Request, data: bytes, document_id: str | None, include_raw_text: bool | None,
         profile: str | None, response: Response) -> IngestResponse | IngestResponseV1:
    state = request.app.state
    out = process_document_pipeline(data, settings=state.settings, provider=state.provider, choice=state.choice,
                                    request_id=request.state.request_id, document_id=document_id,
                                    include_raw_text=include_raw_text, profile=profile)
    # The v1 JSON has no review field; the review result travels in headers instead (body unchanged).
    needs, reasons = (out.needs_review, out.review_reasons) if isinstance(out, IngestResponse) else out._review
    response.headers["X-Needs-Review"] = "true" if needs else "false"
    response.headers["X-Review-Reasons"] = ",".join(reasons)
    return out


@api.post("/ingest-upload", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="Upload a file (PDF, DOCX, JPEG, PNG, WEBP, TIFF, HEIC, AVIF) and get the extraction JSON. "
                  "Several photos or PDFs of ONE report: send them as repeated `files` parts, in page order.")
def ingest_upload(
    request: Request,
    file: UploadFile | None = File(None, description="The medical document. Type is detected from its bytes."),
    files: list[UploadFile] | None = File(None, description="Several photos/PDFs of one report, in page order "
                                                             "(after `file` if both are sent)."),
    document_id: str | None = Form(None),
    include_raw_text: bool | None = Form(None, description="Default from INCLUDE_RAW_TEXT."),
    profile: Profile | None = Query(None, description="Response JSON: 'v1' (spec) or 'v1.1'. Default RESPONSE_PROFILE."),
    response: Response = None,  # type: ignore[assignment]
) -> IngestResponse | IngestResponseV1:
    uploads = ([file] if file is not None else []) + list(files or [])
    if not uploads:
        raise ServiceError("validation_error", "Send the document as `file` (or several parts as `files`).")
    parts: list[bytes] = []
    try:
        for u in uploads:
            parts.append(u.file.read())  # in memory (see middleware / spool limit)
    finally:
        for u in uploads:
            u.file.close()
    return _run(request, parts[0] if len(parts) == 1 else parts, document_id, include_raw_text, profile, response)


@api.post("/ingest-document", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="Backend integration: fetch a pre-signed https URL (allowlisted hosts) and extract")
def ingest_document(request: Request, body: IngestDocumentRequest, response: Response) -> IngestResponse | IngestResponseV1:
    if body.callback_url:
        raise ServiceError("callback_not_supported", "callback_url is not supported in MVP v1; call synchronously.")
    state = request.app.state
    data = fetch_bytes(body.file_url, state.settings, resolver=state.fetch_resolver, transport=state.fetch_transport)
    try:
        return _run(request, data, body.document_id, body.include_raw_text, body.profile, response)
    finally:
        del data
