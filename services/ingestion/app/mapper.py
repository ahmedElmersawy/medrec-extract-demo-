"""The single mapper: internal ExtractionResult -> public IngestResponse (MVP v1.1)."""

from __future__ import annotations

from app.schemas import (
    AllergyOut,
    ConditionOut,
    IngestResponse,
    IngestResponseV1,
    LabOut,
    LabOutV1,
    MedicationOut,
    MedicationOutV1,
    PageTextOut,
    RouteOut,
    VitalOut,
)
from app.services.result import ExtractionResult

_METHOD = {"docx_text": "docx_text_llm", "pdf_text": "pdf_text_llm", "vision": "vision_llm", "fhir": "fhir_structured",
           "apple_health": "apple_health_export", "health_link": "health_link"}


def extraction_method(r: ExtractionResult) -> str:
    branches = {rt.branch for rt in r.routes} - {"skipped"}
    if len(branches) == 1:
        return _METHOD[next(iter(branches))]
    return "mixed"


def to_public(r: ExtractionResult, *, request_id: str, document_id: str | None, include_raw_text: bool,
              review_reasons: list[str]) -> IngestResponse:
    raw_text = page_texts = None
    if include_raw_text:
        raw_text = "\n\n".join(r.page_texts[p] for p in sorted(r.page_texts)) or None
        page_texts = [PageTextOut(page=p, text=r.page_texts[p]) for p in sorted(r.page_texts) if p >= 1]
    return IngestResponse(
        request_id=request_id,
        document_id=document_id,
        extraction_method=extraction_method(r),  # type: ignore[arg-type]
        document_type=r.document_type,
        language=r.language,
        organization=r.organization,
        report_date=r.report_date_iso,
        report_date_original=r.report_date_original,
        pages_processed=r.page_count,
        routes=[RouteOut(page=x.page, branch=x.branch, reason=x.reason) for x in r.routes],
        raw_text=raw_text,
        page_texts=page_texts,
        labs=[LabOut(test_name=x.test_name, value=x.value, unit=x.unit, reference_range=x.reference_range,
                     flag=x.flag, page=x.page) for x in r.labs],
        medications=[MedicationOut(name=x.name, dosage=x.dosage, route=x.route, frequency=x.frequency,
                                   duration=x.duration, instructions=x.instructions, page=x.page)
                     for x in r.medications],
        vitals=[VitalOut(name=x.name, value=x.value, unit=x.unit, measured_at=x.measured_at) for x in r.vitals],
        allergies=[AllergyOut(substance=x.substance, category=x.category, criticality=x.criticality,
                              reactions=x.reactions, clinical_status=x.clinical_status,
                              verification_status=x.verification_status, recorded_at=x.recorded_at, page=x.page)
                   for x in r.allergies],
        conditions=[ConditionOut(name=x.name, category=x.category, clinical_status=x.clinical_status,
                                 verification_status=x.verification_status, onset=x.onset, recorded_at=x.recorded_at,
                                 page=x.page)
                    for x in r.conditions],
        needs_review=bool(review_reasons),
        review_reasons=review_reasons,
        warnings=list(r.warnings),
    )


def to_public_v1(r: ExtractionResult, *, include_raw_text: bool) -> IngestResponseV1:
    """The spec's small JSON. Review still runs internally (the eval harness reads it), but v1 has no
    needs_review field, so the backend cannot see it (a known v1 limitation)."""
    raw_text = ("\n\n".join(r.page_texts[p] for p in sorted(r.page_texts)) or None) if include_raw_text else None
    return IngestResponseV1(
        extraction_method=extraction_method(r),  # type: ignore[arg-type]
        document_type=r.document_type,
        organization=r.organization,
        report_date=r.report_date_iso,
        raw_text=raw_text,
        labs=[LabOutV1(test_name=x.test_name, value=x.value, unit=x.unit, reference_range=x.reference_range)
              for x in r.labs],
        medications=[MedicationOutV1(name=x.name, dosage=x.dosage, frequency=x.frequency) for x in r.medications],
    )
