"""process_document_pipeline: the one code path behind both endpoints. Bytes in, public JSON out."""

from __future__ import annotations

import hashlib
import time

from app import logs
from app.config import Settings
from app.mapper import to_public, to_public_v1
from app.schemas import IngestResponse, IngestResponseV1
from app.services import filetype
from app.services.dates import iso_report_date
from app.services.extractor import extract
from app.services.llm import ProviderChoice
from app.services.llm.base import CallContext, LLMProvider
from app.services.result import ExtractionResult
from app.services.review import review_reasons


def process_document_pipeline(data: bytes, *, settings: Settings, provider: LLMProvider, choice: ProviderChoice,
                              request_id: str, document_id: str | None, include_raw_text: bool | None,
                              profile: str | None = None) -> IngestResponse | IngestResponseV1:
    out, result = run_pipeline(data, settings=settings, provider=provider, choice=choice, request_id=request_id,
                               document_id=document_id, include_raw_text=include_raw_text, profile=profile)
    prof = profile or settings.response_profile
    if prof == "v1":
        return to_public_v1(result, include_raw_text=settings.include_raw_text if include_raw_text is None
                            else include_raw_text)
    return out


def run_pipeline(data: bytes, *, settings: Settings, provider: LLMProvider, choice: ProviderChoice,
                 request_id: str, document_id: str | None, include_raw_text: bool | None,
                 profile: str | None = None) -> tuple[IngestResponse, ExtractionResult]:
    """Always returns the full (v1.1) public object + the internal result; the caller picks the profile.
    `profile` decides which JSON the MODEL is asked for (v1: the small field list only)."""
    """Public JSON + the internal result (route signals, per-call tokens/latency) for the eval harness."""
    t0 = time.perf_counter()
    raw = settings.include_raw_text if include_raw_text is None else include_raw_text
    detected = filetype.detect(data, max_bytes=settings.max_file_bytes, max_pages=settings.max_pages,
                               max_megapixels=settings.max_image_megapixels)
    ctx = CallContext(request_id=request_id, doc_sha256=hashlib.sha256(data).hexdigest(), include_raw_text=raw,
                      profile=profile or settings.response_profile)
    result = extract(data, detected, provider, settings, ctx)

    result.report_date_iso, warn = iso_report_date(result.report_date_original, day_first=settings.date_day_first)
    if warn:
        result.warnings.append(warn)
    if choice.fell_back_to_mock:
        result.warnings.append("mock_provider: no API key configured; output is fixture data, not an extraction")
    reasons = review_reasons(result, mock_provider=choice.name == "mock")
    out = to_public(result, request_id=request_id, document_id=document_id, include_raw_text=raw,
                    review_reasons=reasons)

    logs.event("document_processed", request_id=request_id, kind=detected.kind, size_bytes=detected.size,
               pages=result.page_count,
               routes=",".join(f"{r.page}:{r.branch}:{r.reason}" for r in result.routes),
               calls=len(result.calls), input_tokens=sum(c.input_tokens for c in result.calls),
               output_tokens=sum(c.output_tokens for c in result.calls), provider=result.provider,
               models=",".join(sorted({c.model for c in result.calls})), needs_review=out.needs_review,
               n_labs=len(out.labs), n_meds=len(out.medications),
               duration_ms=round((time.perf_counter() - t0) * 1000, 1))
    return out, result
