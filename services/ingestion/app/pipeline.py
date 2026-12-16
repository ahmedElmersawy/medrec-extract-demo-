"""process_document_pipeline: the one code path behind both endpoints. Bytes in, public JSON out."""

from __future__ import annotations

import hashlib
import time

from app import logs
from app.config import Settings
from app.errors import ServiceError
from app.mapper import to_public, to_public_v1
from app.schemas import IngestResponse, IngestResponseV1
from app.services import apple_health, fhir_reader, filetype
from app.services.dates import iso_report_date
from app.services.extractor import extract
from app.services.filetype import STRUCTURED_KINDS
from app.services.llm import ProviderChoice
from app.services.llm.base import CallContext, LLMProvider
from app.services.result import STRUCTURED, ExtractionResult
from app.services.review import review_reasons
from medrec import consent as consent_rules


def process_document_pipeline(data: bytes | list[bytes] | ExtractionResult, *, settings: Settings,
                              provider: LLMProvider, choice: ProviderChoice, request_id: str, document_id: str | None,
                              include_raw_text: bool | None, profile: str | None = None,
                              consent: frozenset[str] = frozenset(),
                              ) -> IngestResponse | IngestResponseV1:
    """`data` is the file(s), or an ExtractionResult already read by code (a health link)."""
    out, result = run_pipeline(data, settings=settings, provider=provider, choice=choice, request_id=request_id,
                               document_id=document_id, include_raw_text=include_raw_text, profile=profile,
                               consent=consent)
    prof = profile or settings.response_profile
    if prof == "v1":
        v1 = to_public_v1(result, include_raw_text=settings.include_raw_text if include_raw_text is None
                          else include_raw_text)
        v1._review = (out.needs_review, list(out.review_reasons))  # sent as response headers, not in the JSON
        return v1
    return out


def check_ai_consent(consent: frozenset[str], settings: Settings, choice: ProviderChoice) -> None:
    """Right before the document would go to the model. The mock provider sends nothing anywhere."""
    if not settings.consent_required or choice.name == "mock":
        return
    missing = consent_rules.missing_for_ai(consent, settings.ai_provider_abroad)
    if missing:
        raise ServiceError("ai_consent_required", consent_rules.message(missing))


def _read_structured(data: bytes, kind: str, settings: Settings) -> ExtractionResult:
    t_read = time.perf_counter()
    if kind == "fhir":
        result = fhir_reader.read_fhir(data, max_resources=settings.max_fhir_resources)
    else:
        result = apple_health.read_export(data, settings)
    result.timings_ms = {"structured_read": (time.perf_counter() - t_read) * 1000}
    return result


def run_pipeline(data: bytes | list[bytes] | ExtractionResult, *, settings: Settings, provider: LLMProvider,
                 choice: ProviderChoice, request_id: str, document_id: str | None, include_raw_text: bool | None,
                 profile: str | None = None, consent: frozenset[str] = frozenset(),
                 ) -> tuple[IngestResponse, ExtractionResult]:
    """Always returns the full (v1.1) public object + the internal result; the caller picks the profile.
    `profile` decides which JSON the MODEL is asked for (v1: the small field list only).
    The internal result carries stage timings and per-call usage for the eval harness's trace."""
    t0 = time.perf_counter()
    raw = settings.include_raw_text if include_raw_text is None else include_raw_text
    if isinstance(data, ExtractionResult):  # a health link, already read by code
        result, kind, n_files, size, t_detect = data, data.source_kind, 1, 0, 0.0
    else:
        parts = data if isinstance(data, list) else [data]
        if not parts:
            raise ServiceError("empty_file", "No file was uploaded.")
        if len(parts) > settings.max_files_per_report:
            raise ServiceError("too_many_files", f"At most {settings.max_files_per_report} files can make one report.")
        # every file gets the same checks as a single upload (type, size, password, damage, pages, pixels)
        found = [filetype.detect(p, max_bytes=settings.max_file_bytes, max_pages=settings.max_pages,
                                 max_megapixels=settings.max_image_megapixels,
                                 max_export_bytes=settings.max_health_export_bytes) for p in parts]
        if len(parts) > 1:
            if any(d.kind in ("docx", *STRUCTURED_KINDS) for d in found):
                raise ServiceError("unsupported_combination", "A Word, FHIR or Apple Health file must be uploaded "
                                                              "on its own; several files can be photos or PDFs.")
            if sum(d.pages or 1 for d in found) > settings.max_pages:
                raise ServiceError("too_many_pages", f"The files have more than {settings.max_pages} pages together.")
        detected = found[0]
        kind, n_files, size = (detected.kind if len(parts) == 1 else "multi"), len(parts), sum(d.size for d in found)
        t_detect = (time.perf_counter() - t0) * 1000
        if detected.kind in STRUCTURED_KINDS:  # already structured: read by code, no model call
            result = _read_structured(parts[0], detected.kind, settings)
        else:
            check_ai_consent(consent, settings, choice)
            sha = hashlib.sha256(parts[0]).hexdigest() if len(parts) == 1 else \
                hashlib.sha256(b"".join(hashlib.sha256(p).digest() for p in parts)).hexdigest()
            ctx = CallContext(request_id=request_id, doc_sha256=sha, include_raw_text=raw,
                              profile=profile or settings.response_profile)
            result = extract(parts[0] if len(parts) == 1 else list(zip(parts, found)), detected, provider,
                             settings, ctx)
    structured = all(r.branch in STRUCTURED for r in result.routes)

    t1 = time.perf_counter()
    result.report_date_iso, warn = iso_report_date(result.report_date_original, day_first=settings.date_day_first,
                                                   month_first=settings.date_month_first)
    if warn:
        result.warnings.append(warn)
    if choice.fell_back_to_mock and not structured:
        result.warnings.append("mock_provider: no API key configured; output is fixture data, not an extraction")
    reasons = review_reasons(result, mock_provider=choice.name == "mock" and not structured)
    if structured and "document_type_other" in reasons:
        # read by code: "other" only means the file mixes kinds (or is a patient summary); nothing was guessed
        reasons.remove("document_type_other")
    t2 = time.perf_counter()
    out = to_public(result, request_id=request_id, document_id=document_id, include_raw_text=raw,
                    review_reasons=reasons)
    if (profile or settings.response_profile) == "v1":
        to_public_v1(result, include_raw_text=raw)  # timed here; the caller builds the v1 object it returns
    t3 = time.perf_counter()
    result.timings_ms = {"file_detection": round(t_detect, 2), **{k: round(v, 2) for k, v in result.timings_ms.items()},
                         "validation_review": round((t2 - t1) * 1000, 2), "mapping": round((t3 - t2) * 1000, 2),
                         "total": round((t3 - t0) * 1000, 2)}

    logs.event("document_processed", request_id=request_id, kind=kind, files=n_files, size_bytes=size,
               pages=result.page_count,
               routes=",".join(f"{r.page}:{r.branch}:{r.reason}" for r in result.routes),
               calls=len(result.calls), input_tokens=sum(c.input_tokens for c in result.calls),
               output_tokens=sum(c.output_tokens for c in result.calls), provider=result.provider,
               models=",".join(sorted({c.model for c in result.calls})), needs_review=out.needs_review,
               n_labs=len(out.labs), n_meds=len(out.medications), n_vitals=len(out.vitals),
               n_allergies=len(out.allergies), n_conditions=len(out.conditions),
               identifiers_masked=result.identifiers_masked,
               duration_ms=round((time.perf_counter() - t0) * 1000, 1))
    return out, result
