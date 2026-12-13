"""API routes. Every ingestion endpoint calls the same `process_document_pipeline`."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Header, Query, Request, Response, UploadFile
from starlette.concurrency import run_in_threadpool

from app.errors import ServiceError
from app.pipeline import process_document_pipeline
from app.schemas import (
    EmailDocument,
    EmailIngestResponse,
    ErrorDetail,
    ErrorResponse,
    IngestDocumentRequest,
    IngestResponse,
    IngestResponseV1,
    Profile,
)
from app.security import require_internal_key
from app.services import email_intake, filetype, health_links
from app.services.fetch import fetch_bytes
from app.services.fhir_reader import looks_like_fhir
from medrec import consent as consent_rules

ERRORS = {code: {"model": ErrorResponse} for code in (400, 401, 413, 415, 422, 500, 502, 504)}

api = APIRouter(prefix="/api/v1/ai", tags=["ingestion"], dependencies=[Depends(require_internal_key)])


def patient_consent(value: str | None = Header(
        None, alias=consent_rules.HEADER,
        description="The patient's consent switches that are ON, e.g. 'store,ai,abroad'. Needed before a document "
                    "goes to the AI model: 'ai', plus 'abroad' while the provider is outside Saudi Arabia. "
                    "FHIR, Apple Health and health links are read by code and do not need it.")) -> frozenset[str]:
    try:
        return consent_rules.parse(value)
    except consent_rules.ConsentError as e:
        raise ServiceError("validation_error", str(e)) from None


def _run(request: Request, data: bytes, document_id: str | None, include_raw_text: bool | None,
         profile: str | None, response: Response, consent: frozenset[str] = frozenset(),
         ) -> IngestResponse | IngestResponseV1:
    state = request.app.state
    out = process_document_pipeline(data, settings=state.settings, provider=state.provider, choice=state.choice,
                                    request_id=request.state.request_id, document_id=document_id,
                                    include_raw_text=include_raw_text, profile=profile, consent=consent)
    # The v1 JSON has no review field; the review result travels in headers instead (body unchanged).
    needs, reasons = (out.needs_review, out.review_reasons) if isinstance(out, IngestResponse) else out._review
    response.headers["X-Needs-Review"] = "true" if needs else "false"
    response.headers["X-Review-Reasons"] = ",".join(reasons)
    return out


@api.post("/ingest-upload", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="Upload a file (PDF, DOCX, JPEG, PNG, WEBP, TIFF, HEIC, AVIF, FHIR JSON) and get the extraction JSON. "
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
    consent: frozenset[str] = Depends(patient_consent),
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
    return _run(request, parts[0] if len(parts) == 1 else parts, document_id, include_raw_text, profile, response,
                consent)


@api.post("/ingest-document", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="Backend integration: fetch a pre-signed https URL (allowlisted hosts) and extract")
def ingest_document(request: Request, body: IngestDocumentRequest, response: Response,
                    consent: frozenset[str] = Depends(patient_consent)) -> IngestResponse | IngestResponseV1:
    if body.callback_url:
        raise ServiceError("callback_not_supported", "callback_url is not supported in MVP v1; call synchronously.")
    state = request.app.state
    data = fetch_bytes(body.file_url, state.settings, resolver=state.fetch_resolver, transport=state.fetch_transport)
    try:
        return _run(request, data, body.document_id, body.include_raw_text, body.profile, response, consent)
    finally:
        del data


FHIR_TYPES = ("application/fhir+json", "application/json")


@api.post("/ingest-fhir", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="Send FHIR JSON as the request body (a Bundle, one resource, or NDJSON) and get the same JSON. "
                  "Read without a model: labs from Observation/DiagnosticReport, medications from "
                  "MedicationRequest/MedicationStatement.")
async def ingest_fhir(
    request: Request,
    response: Response,
    document_id: str | None = Query(None),
    include_raw_text: bool | None = Query(None, description="FHIR has no page text: raw_text is always null."),
    profile: Profile | None = Query(None, description="Response JSON: 'v1' (spec) or 'v1.1'. Default RESPONSE_PROFILE."),
) -> IngestResponse | IngestResponseV1:
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype not in FHIR_TYPES and not ctype.endswith("+ndjson") and ctype != "application/x-ndjson":
        raise ServiceError("unsupported_file_type", "Send FHIR JSON with Content-Type application/fhir+json.")
    data = await request.body()  # size-capped by the middleware; in memory only
    if data and looks_like_fhir(data) != "fhir":
        raise ServiceError("unsupported_file_type", "The body is not FHIR JSON (no resourceType).")
    try:
        return await run_in_threadpool(_run, request, data, document_id, include_raw_text, profile, response)
    finally:
        del data


@api.post("/ingest-email", response_model=EmailIngestResponse, responses=ERRORS,
          summary="Inbound email (raw RFC 822 bytes, Content-Type message/rfc822): every report attachment becomes "
                  "one document. Works with any inbound-email provider. The service never sends email.")
async def ingest_email(
    request: Request,
    include_raw_text: bool | None = Query(None),
    profile: Profile | None = Query(None, description="JSON of each document: 'v1' (spec) or 'v1.1'."),
    consent: frozenset[str] = Depends(patient_consent),
) -> EmailIngestResponse:
    raw = await request.body()  # size-capped by the middleware; in memory only
    try:
        return await run_in_threadpool(_email, request, raw, include_raw_text, profile, consent)
    finally:
        del raw


def _email(request: Request, raw: bytes, include_raw_text: bool | None, profile: str | None,
           consent: frozenset[str] = frozenset()) -> EmailIngestResponse:
    state = request.app.state
    s = state.settings
    parts = email_intake.read_email(raw, max_attachments=s.max_files_per_report,
                                    min_inline_bytes=s.email_min_inline_image_kb * 1024)
    docs: list[EmailDocument] = []
    for position, data in parts.attachments:
        try:
            out = process_document_pipeline(data, settings=s, provider=state.provider, choice=state.choice,
                                            request_id=request.state.request_id, document_id=None,
                                            include_raw_text=include_raw_text, profile=profile, consent=consent)
            needs, reasons = (out.needs_review, out.review_reasons) if isinstance(out, IngestResponse) else out._review
            docs.append(EmailDocument(attachment=position, needs_review=needs, review_reasons=list(reasons),
                                      result=out))
        except ServiceError as e:  # one bad attachment does not hide the others
            docs.append(EmailDocument(attachment=position,
                                      error=ErrorDetail(error_code=e.error_code, message=e.message)))
    return EmailIngestResponse(request_id=request.state.request_id, documents=docs,
                               skipped_attachments=parts.skipped, sender_check=parts.auth)


@api.post("/ingest-health-link", response_model=IngestResponseV1 | IngestResponse, responses=ERRORS,
          summary="A SMART Health Link (shlink:/ or a viewer URL with #shlink:/), a SMART Health Card (shc:/), or a "
                  "photo of its QR code. Read by code, without a model.")
def ingest_health_link(
    request: Request,
    response: Response,
    link: str | None = Form(None, description="The link or shc:/ code. Never logged (it holds the key)."),
    passcode: str | None = Form(None, description="Only for links that ask for one."),
    qr_image: UploadFile | None = File(None, description="Instead of `link`: a photo of the QR code."),
    document_id: str | None = Form(None),
    profile: Profile | None = Query(None),
) -> IngestResponse | IngestResponseV1:
    state = request.app.state
    if qr_image is not None:
        try:
            img = qr_image.file.read()
        finally:
            qr_image.file.close()
        det = filetype.detect(img, max_bytes=state.settings.max_file_bytes, max_pages=1,
                              max_megapixels=state.settings.max_image_megapixels)
        if not det.is_image:
            raise ServiceError("unsupported_file_type", "The QR code must be a photo (JPEG, PNG, HEIC...).")
        link = health_links.decode_qr(img)
    if not link or not link.strip():
        raise ServiceError("validation_error", "Send `link` or `qr_image`.")
    result = health_links.read_health_link(link, passcode, state.settings, request=state.health_link_requester)
    return _run(request, result, document_id, False, profile, response)  # type: ignore[arg-type]
