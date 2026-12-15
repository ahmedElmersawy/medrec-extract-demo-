"""Public API contract (MVP v1.1). This is the ONLY place the output shape is defined.

The extraction engine (`app/services/`) never imports this module; `app/mapper.py` converts
its internal result to these models. Changing the public JSON = edit this file + the mapper.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr

DocumentType = Literal["laboratory_report", "prescription", "radiology_report", "discharge_summary", "other"]
ExtractionMethod = Literal["docx_text_llm", "pdf_text_llm", "vision_llm", "mixed", "fhir_structured",
                           "apple_health_export", "health_link"]
Language = Literal["ar", "en", "mixed"]
Branch = Literal["docx_text", "pdf_text", "vision", "fhir", "apple_health", "health_link", "skipped"]
# skipped = blank page; fhir / apple_health / health_link = structured data read by code, without a model


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RouteOut(_Out):
    page: int = Field(ge=1)
    branch: Branch
    reason: str


class PageTextOut(_Out):
    page: int = Field(ge=1)
    text: str


class LabOut(_Out):
    test_name: str | None
    value: str | None = Field(description="Exactly as printed, e.g. '<0.5' or '١٣٫٥'. Never converted.")
    unit: str | None
    reference_range: str | None
    flag: str | None = Field(default=None, description="Flag printed on the report (H/L/*), copied as printed.")
    page: int | None = None


class MedicationOut(_Out):
    name: str | None
    dosage: str | None
    route: str | None = None
    frequency: str | None = Field(description="As printed, e.g. '1+0+1'.")
    duration: str | None = None
    instructions: str | None = None
    page: int | None = None


class VitalOut(_Out):
    name: str | None
    value: str | None = Field(description="As written in the source. Never converted.")
    unit: str | None
    measured_at: str | None = Field(default=None, description="When it was measured, as written in the source.")


class AllergyOut(_Out):
    substance: str | None = Field(description="What the patient reacts to, as written in the source.")
    category: str | None = Field(description="FHIR codes: food, medication, environment, biologic.")
    criticality: str | None = Field(description="FHIR code: low, high, unable-to-assess. Copied, not judged.")
    reactions: str | None = Field(description="The reactions recorded (e.g. 'Hives; Wheezing').")
    clinical_status: str | None = Field(description="FHIR code: active, inactive, resolved.")
    verification_status: str | None = Field(description="FHIR code: unconfirmed, presumed, confirmed.")
    recorded_at: str | None = Field(description="When it was recorded, as written in the source.")
    page: int | None = Field(default=None, description="The page it was read from (scans and PDFs); null for "
                                                       "structured files.")


class ConditionOut(_Out):
    name: str | None = Field(description="The diagnosis or problem, as written in the source.")
    category: str | None = Field(description="FHIR codes: problem-list-item, encounter-diagnosis, health-concern.")
    clinical_status: str | None = Field(description="FHIR code: active, recurrence, relapse, inactive, remission, "
                                                    "resolved.")
    verification_status: str | None = Field(description="FHIR code: unconfirmed, provisional, differential, "
                                                        "confirmed.")
    onset: str | None = Field(description="When it started, as written in the source.")
    recorded_at: str | None = Field(description="When it was recorded, as written in the source.")
    page: int | None = Field(default=None, description="The page it was read from (scans and PDFs); null for "
                                                       "structured files.")


class IngestResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    document_id: str | None = None
    extraction_method: ExtractionMethod
    document_type: DocumentType
    language: Language | None = None
    organization: str | None = None
    report_date: str | None = Field(
        default=None, description="ISO YYYY-MM-DD only when Gregorian and unambiguous; otherwise null."
    )
    report_date_original: str | None = Field(default=None, description="The date exactly as printed.")
    pages_processed: int
    routes: list[RouteOut]
    raw_text: str | None = None
    page_texts: list[PageTextOut] | None = Field(
        default=None, description="With include_raw_text: the same text page by page, for the page search "
                                  "(Feature 2, /rag/index-pages). Null otherwise.")
    labs: list[LabOut]
    medications: list[MedicationOut]
    vitals: list[VitalOut] = Field(default_factory=list, description="Body measurements (blood pressure, heart "
                                   "rate, weight...) from FHIR or Apple Health files only; empty for scans.")
    allergies: list[AllergyOut] = Field(default_factory=list, description="Allergies and intolerances: from FHIR, "
                                        "Apple Health or health-link files, or read from the document's pages "
                                        "(substance, reactions and page only; flagged for review).")
    conditions: list[ConditionOut] = Field(default_factory=list, description="Diagnoses and problems from FHIR, "
                                           "Apple Health or health-link files only; empty for scans.")
    needs_review: bool
    review_reasons: list[str]
    warnings: list[str]


# ---- MVP v1: exactly the Feature 0 spec's JSON (default profile) ----

class LabOutV1(_Out):
    test_name: str | None
    value: str | None = Field(description="Exactly as printed, e.g. '<0.5' or '١٣٫٥'. Never converted.")
    unit: str | None
    reference_range: str | None


class MedicationOutV1(_Out):
    name: str | None
    dosage: str | None
    frequency: str | None = Field(description="As printed, e.g. '1+0+1'.")


class IngestResponseV1(_Out):
    status: Literal["success"] = "success"
    extraction_method: ExtractionMethod
    document_type: DocumentType
    organization: str | None = None
    report_date: str | None = Field(
        default=None, description="ISO YYYY-MM-DD only when Gregorian and unambiguous; otherwise null.")
    raw_text: str | None = None
    labs: list[LabOutV1]
    medications: list[MedicationOutV1]
    # Not part of the JSON: the internal review result, sent as X-Needs-Review / X-Review-Reasons headers.
    _review: tuple[bool, list[str]] = PrivateAttr(default=(False, []))


IngestResponseV11 = IngestResponse  # the bigger JSON (profile "v1.1")
Profile = Literal["v1", "v1.1"]


class ErrorResponse(_Out):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class ErrorDetail(_Out):
    error_code: str
    message: str


class EmailDocument(_Out):
    attachment: int = Field(description="Position among the email's attachments (1 = first), skipped ones counted.")
    needs_review: bool | None = None
    review_reasons: list[str] = Field(default_factory=list)
    result: IngestResponseV1 | IngestResponse | None = None
    error: ErrorDetail | None = None


class EmailIngestResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    documents: list[EmailDocument] = Field(description="One per report attachment; each has a result OR an error.")
    skipped_attachments: int = Field(description="Attachments of other types and small inline pictures (logos).")
    sender_check: dict[str, str] = Field(default_factory=dict, description="spf/dkim/dmarc from the top "
                                         "Authentication-Results header (trust it only if our provider added it).")


class IngestDocumentRequest(BaseModel):
    """Body of POST /api/v1/ai/ingest-document (backend -> AI service)."""

    model_config = ConfigDict(extra="ignore")

    file_url: str = Field(description="https pre-signed URL on an allowed host.")
    document_id: str | None = None
    user_id: str | None = None
    mime_type: str | None = Field(default=None, description="Informational only; the type is detected from bytes.")
    include_raw_text: bool | None = None
    profile: Profile | None = Field(default=None, description="Response JSON: 'v1' (spec) or 'v1.1'. Default from RESPONSE_PROFILE.")
    callback_url: str | None = Field(default=None, description="Not supported in MVP v1; must be null.")


class HealthResponse(_Out):
    status: Literal["ok"] = "ok"
    version: str
    provider: str
    provider_fallback_to_mock: bool
    text_model: str | None
    vision_model: str | None
