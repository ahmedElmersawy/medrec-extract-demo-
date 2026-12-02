"""API routes. Both ingestion endpoints call the same `process_document_pipeline`.
/ingest-document (safe URL fetch) arrives in milestone 4."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.pipeline import process_document_pipeline
from app.schemas import ErrorResponse, IngestResponse
from app.security import require_internal_key

ERRORS = {code: {"model": ErrorResponse} for code in (400, 401, 413, 415, 422, 500, 502, 504)}

api = APIRouter(prefix="/api/v1/ai", tags=["ingestion"], dependencies=[Depends(require_internal_key)])


@api.post("/ingest-upload", response_model=IngestResponse, responses=ERRORS,
          summary="Upload a file (PDF, DOCX, JPEG, PNG, WEBP, TIFF, HEIC) and get the extraction JSON")
def ingest_upload(
    request: Request,
    file: UploadFile = File(..., description="The medical document. Type is detected from its bytes."),
    document_id: str | None = Form(None),
    include_raw_text: bool | None = Form(None, description="Default from INCLUDE_RAW_TEXT."),
) -> IngestResponse:
    try:
        data = file.file.read()  # in memory (see middleware / spool limit)
    finally:
        file.file.close()
    state = request.app.state
    return process_document_pipeline(data, settings=state.settings, provider=state.provider, choice=state.choice,
                                     request_id=request.state.request_id, document_id=document_id,
                                     include_raw_text=include_raw_text)
