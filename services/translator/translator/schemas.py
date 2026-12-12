"""Request (Layer 0 v1.1 output, the fields this layer needs) and response models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from translator.facts import NotComparedReason, Position

Language = Literal["ar", "en"]


class _In(BaseModel):
    # Layer 0 sends more fields than we need (raw_text, routes...): ignore them, never echo them.
    model_config = ConfigDict(extra="ignore")


class LabIn(_In):
    test_name: str | None = Field(default=None, max_length=200)
    value: str | None = Field(default=None, max_length=100)
    unit: str | None = Field(default=None, max_length=60)
    reference_range: str | None = Field(default=None, max_length=200)
    flag: str | None = Field(default=None, max_length=20)
    page: int | None = None


class MedicationIn(_In):
    name: str | None = Field(default=None, max_length=200)
    dosage: str | None = Field(default=None, max_length=100)
    route: str | None = Field(default=None, max_length=60)
    frequency: str | None = Field(default=None, max_length=100)
    duration: str | None = Field(default=None, max_length=100)
    instructions: str | None = Field(default=None, max_length=300)
    page: int | None = None


class ReportIn(_In):
    """The Layer 0 response (profile v1.1). v1 also works: missing fields default to empty."""

    document_type: str | None = None
    report_date: str | None = None
    labs: list[LabIn] = Field(default_factory=list)
    medications: list[MedicationIn] = Field(default_factory=list)
    needs_review: bool = False
    review_reasons: list[str] = Field(default_factory=list)


class TranslateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report: ReportIn
    language: Language = Field(description="Language of the explanation shown to the patient.")
    document_id: str | None = Field(default=None, max_length=100)


# ---------------------------------------------------------------- response


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Overview(_Out):
    labs_total: int
    above_range: int
    below_range: int
    within_range: int
    not_compared: int
    printed_flag_disagreements: int
    text: str = Field(description="Written by code from the counts above, not by AI.")


class LabExplained(_Out):
    item_id: str = Field(description="Stable id inside this response: lab-<index in report.labs>.")
    source: LabIn = Field(description="The Layer 0 item, copied unchanged.")
    position: Position = Field(description="Computed by code from the printed value and printed range.")
    not_compared_reason: NotComparedReason | None
    printed_flag_disagrees: bool
    position_text: str = Field(description="Written by code, not by AI.")
    about_test: str | None = Field(description="AI: what the test measures, in general. Null if not available.")
    general_context: str | None = Field(description="AI: general, non-diagnostic context for a result outside "
                                                     "the printed range. Null otherwise.")
    explanation_source: Literal["ai", "none"]
    needs_review: bool


class MedicationExplained(_Out):
    item_id: str = Field(description="med-<index in report.medications>.")
    source: MedicationIn
    about_medicine: str | None = Field(description="AI: what this kind of medicine is generally used for.")
    explanation_source: Literal["ai", "none"]


class ModelInfo(_Out):
    provider: str
    model: str | None


class TranslateResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    document_id: str | None
    language: Language
    content_label: Literal["ai_interpretation"] = "ai_interpretation"
    disclaimer: str
    based_on_unreviewed_extraction: bool = Field(
        description="True when Layer 0 marked the extraction for review: show it with care.")
    overview: Overview
    labs: list[LabExplained]
    medications: list[MedicationExplained]
    model: ModelInfo
    warnings: list[str]


class ErrorResponse(_Out):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class HealthResponse(_Out):
    status: Literal["ok"] = "ok"
    version: str
    provider: str
    model: str | None
    provider_fallback_to_mock: bool
