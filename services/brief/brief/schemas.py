"""Request and response of POST /api/v1/ai/visit-brief.

Input: the patient's Layer 1 record (read leniently), what the patient typed, the earlier recorded visits the
patient picked (Feature 1 results), and options. Output: the brief content (the app shows it on screen) and the PDF.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Lang = Literal["en", "ar", "both"]


class _In(BaseModel):
    model_config = ConfigDict(extra="ignore")


# ---------- input: the Layer 1 record ----------


class InSource(_In):
    provided_by: str | None = None
    channel: str | None = None
    received_at: str | None = None


class InDocument(_In):
    document_id: str = Field(min_length=1, max_length=128)
    date: str | None = None
    document_type: str = "other"
    organization: str | None = None
    duplicate_of: str | None = None
    needs_review: bool | None = None
    source: InSource | None = None


class InPoint(_In):
    date: str | None = None
    value: str | None = None
    reference_range: str | None = None
    flag: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InChange(_In):
    from_date: str
    to_date: str
    from_value: str
    to_value: str
    difference: str
    percent: str | None = None
    days: int


class InTest(_In):
    test_key: str
    name: str
    unit: str | None = None
    results: list[InPoint] = Field(default_factory=list)
    latest: InPoint | None = None
    change: InChange | None = None
    conflicting_dates: list[str] = Field(default_factory=list)


class InMedEntry(_In):
    dosage: str | None = None
    frequency: str | None = None
    route: str | None = None
    duration: str | None = None
    instructions: str | None = None
    first_seen: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InMedication(_In):
    medication_key: str
    name: str
    history: list[InMedEntry] = Field(default_factory=list)
    last_seen: str | None = None


class InReading(_In):
    measured_at: str | None = None
    value: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InVital(_In):
    vital_key: str
    name: str
    unit: str | None = None
    readings: list[InReading] = Field(default_factory=list)
    latest: InReading | None = None


class InAllergy(_In):
    allergy_key: str
    substance: str
    reactions: str | None = None
    criticality: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InCondition(_In):
    condition_key: str
    name: str
    onset: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InRecord(_In):
    documents: list[InDocument] = Field(default_factory=list, max_length=500)
    tests: list[InTest] = Field(default_factory=list, max_length=5000)
    medications: list[InMedication] = Field(default_factory=list, max_length=1000)
    vitals: list[InVital] = Field(default_factory=list, max_length=200)
    allergies: list[InAllergy] = Field(default_factory=list, max_length=500)
    conditions: list[InCondition] = Field(default_factory=list, max_length=500)
    review_reasons: list[str] = Field(default_factory=list)


# ---------- input: what the patient typed ----------


class ApprovedSuggestion(_In):
    en: str | None = Field(default=None, max_length=300)
    ar: str | None = Field(default=None, max_length=300)
    source: Literal["ai", "code", "patient"] = "patient"


class PatientInput(_In):
    reason: str | None = Field(default=None, max_length=500, description="Why the patient is going to the doctor.")
    symptoms: str | None = Field(default=None, max_length=500)
    questions: list[Annotated[str, Field(max_length=200)]] = Field(default_factory=list, max_length=5,
                                 description="Up to 5 questions for the doctor, 200 characters each.")
    allergies: str | None = Field(default=None, max_length=300, description="As typed. Shown as reported by the patient.")
    conditions: str | None = Field(default=None, max_length=300, description="Long-term conditions, as typed.")
    confirmed_medications: list[str] = Field(
        default_factory=list, max_length=200,
        description="medication_key values from the record that the patient says they take now.")
    other_medications: list[Annotated[str, Field(max_length=100)]] = Field(default_factory=list, max_length=10,
                                         description="Medicines the patient takes that are not in any document.")
    pinned_tests: list[str] = Field(default_factory=list, max_length=50, description="test_key values to show first.")
    hidden_tests: list[str] = Field(default_factory=list, max_length=500, description="test_key values to leave out.")
    name: str | None = Field(default=None, max_length=100)
    age: str | None = Field(default=None, max_length=20)
    approved_suggestions: list[ApprovedSuggestion] | None = Field(default=None, max_length=4, description=(
        "The suggested questions the patient kept (as returned in `suggested_questions`, possibly edited). "
        "Given (even empty): the final brief, made with these and no model call. Missing: a preview with new "
        "suggestions."))


# ---------- input: earlier recorded visits the patient picked (Feature 1 results) ----------


class InVisitMedication(_In):
    name: str | None = None
    dosage: str | None = None
    frequency: str | None = None
    context: str | None = None  # prescribed | continued | changed | stopped | mentioned


class InVisitTest(_In):
    name: str | None = None


class InVisit(_In):
    date: str | None = Field(default=None, description="Date of the visit (ISO). The app knows it; Feature 1 does not.")
    clinic: str | None = Field(default=None, max_length=200)
    language: str | None = None
    visit_title: str | None = None
    chief_complaint: str | None = None
    preliminary_assessment: str | None = None
    medications: list[InVisitMedication] = Field(default_factory=list)
    ordered_tests: list[InVisitTest] = Field(default_factory=list)


class TimeWindow(_In):
    start_date: date
    end_date: date

    @model_validator(mode="after")
    def _order(self) -> TimeWindow:
        if self.start_date > self.end_date:
            raise ValueError("start_date is after end_date")
        if (self.end_date - self.start_date).days > 3660:
            raise ValueError("the window is longer than 10 years")
        return self


class BriefOptions(_In):
    language: Lang = Field(default="both", description="en, ar or both ('ar-en' and 'en-ar' mean both).")
    time_window: TimeWindow | None = Field(default=None, description=(
        "The dates the patient picked (last 7, 30, 60 days or custom). Replaces as_of and period_months: the brief "
        "date is end_date, and results, medicines and vital signs are those dated inside the window."))
    one_page: bool = Field(default=True, description=(
        "One page, no appendix (the spec). The rest of the record stays in `content.appendix` for the app. "
        "false: page 1 plus the printed appendix."))
    suggest_questions: bool = Field(default=True, description=(
        "Suggest 3-4 questions for the doctor (code, or the model when the service allows it and the patient "
        "consented). Shown in the preview for the patient to approve."))
    as_of: date | None = Field(default=None, description="The brief date. Default: today.")
    period_months: int = Field(default=12, ge=1, le=120)
    max_tests: int = Field(default=10, ge=1, le=15, description="Most tests on page 1. All are in the appendix.")
    show_identity: bool = Field(default=False, description="Show the patient's name and age. Off by default.")
    translate: bool = Field(default=True, description="Translate the patient's typed text when the service allows it.")
    show_recorded_allergies_conditions: bool = Field(default=False, description=(
        "DRAFT, off by default (D128): also show the allergies and conditions found in the documents, in their own "
        "section, apart from what the patient typed. For the doctor review; not for patients until approved."))

    @field_validator("language", mode="before")
    @classmethod
    def _both(cls, v: object) -> object:
        return "both" if isinstance(v, str) and v.lower() in ("ar-en", "en-ar") else v


class VisitBriefRequest(_In):
    record: InRecord
    patient: PatientInput = Field(default_factory=PatientInput)
    visits: list[InVisit] = Field(default_factory=list, max_length=10)
    options: BriefOptions = Field(default_factory=BriefOptions)


# ---------- output ----------


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Source(_Out):
    n: int = Field(description="Number in the document list.")
    document_id: str
    date: str | None
    document_type: str
    organization: str | None
    duplicate_of: int | None = None
    channel: str | None = Field(default=None, description="How the patient's copy arrived (Layer 1 source).")


class PatientText(_Out):
    field: str
    original: str
    original_language: Literal["en", "ar"]
    translation: str | None = None
    translation_language: Literal["en", "ar"] | None = None
    translation_failed: bool = False


class TestRow(_Out):
    test_key: str
    name: str
    unit: str | None
    value: str | None
    date: str | None
    flag: str | None
    reference_range: str | None
    previous_value: str | None
    previous_date: str | None
    difference: str | None
    percent: str | None
    days: int | None
    sources: list[int]
    pinned: bool = False


class MedRow(_Out):
    medication_key: str
    name: str
    dosage: str | None
    frequency: str | None
    route: str | None
    last_seen: str | None
    sources: list[int]
    confirmed: bool


class VitalRow(_Out):
    vital_key: str
    name: str
    unit: str | None
    value: str | None
    date: str | None
    previous_value: str | None
    previous_date: str | None
    sources: list[int]


class RecordedRow(_Out):
    kind: Literal["allergy", "condition"]
    key: str
    name: str
    details: str | None = Field(description="Reactions (allergy) or onset (condition), as written.")
    status: str | None = Field(description="FHIR clinical status code as written (active, resolved...), or null.")
    verification: str | None = Field(description="FHIR verification code as written (unconfirmed...), or null.")
    last_seen: str | None
    sources: list[int]


class VisitRow(_Out):
    date: str | None
    clinic: str | None
    title: str | None
    assessment: str | None
    started: list[str]
    changed: list[str]
    stopped: list[str]
    tests_ordered: list[str]


class Check(_Out):
    code: str
    en: str
    ar: str


class Page1(_Out):
    tests: list[TestRow]
    confirmed_medications: list[MedRow]
    other_medications: list[str]
    unconfirmed_medications: list[MedRow]
    vitals: list[VitalRow]
    checks: list[Check]
    more_tests: int = Field(description="Tests in the period not on page 1 (see the appendix).")
    more_unconfirmed: int
    recorded: list[RecordedRow] = Field(default_factory=list, description=(
        "Allergies, then conditions, from the documents (draft option; empty when off)."))
    more_recorded: int = Field(default=0, description="Recorded conditions not on page 1 (see the appendix).")
    more_recorded_allergies: int = Field(default=0, description=(
        "Recorded allergies not on page 1: only when the patient's own text leaves no room (last resort)."))
    more_suggestions: int = Field(default=0, description="Suggested questions not on page 1 (last resort).")
    translations_in_appendix: bool = Field(default=False, description=(
        "True when the translations of the patient's text did not fit on page 1: page 1 shows the patient's "
        "original words only and the appendix shows them with their translations."))


class ResultCell(_Out):
    date: str | None
    value: str | None
    flag: str | None
    reference_range: str | None
    sources: list[int]


class AppendixTest(_Out):
    test_key: str
    name: str
    unit: str | None
    results: list[ResultCell] = Field(description="Newest first; undated last.")


class Appendix(_Out):
    tests: list[AppendixTest] = Field(description="Every test series with all its results.")
    medications: list[MedRow]
    vitals: list[VitalRow]
    visits: list[VisitRow]
    checks: list[Check]
    documents: list[Source]
    recorded: list[RecordedRow] = Field(default_factory=list, description="Every recorded allergy and condition "
                                                                          "(draft option; empty when off).")


class Suggestion(_Out):
    en: str | None = None
    ar: str | None = None
    source: Literal["ai", "code", "patient"] = Field(description=(
        "ai: written by the model and checked by code; code: a fixed sentence filled from the facts; patient: "
        "approved (possibly edited) by the patient."))
    about: list[str] = Field(default_factory=list, description="Tests or medicines the question is about.")


class BriefContent(_Out):
    language: Lang
    as_of: str
    period_from: str
    period_months: int | None = Field(description="null when the patient picked the dates (time_window).")
    period_label_en: str = ""
    period_label_ar: str = ""
    one_page: bool = True
    suggestions: list[Suggestion] = Field(default_factory=list, description=(
        "Questions on the brief: suggested (preview) or approved by the patient (final)."))
    suggestions_approved: bool = False
    name: str | None
    age: str | None
    patient_text: list[PatientText]
    allergies: PatientText | None
    conditions: PatientText | None
    page1: Page1
    appendix: Appendix


class WindowOut(_Out):
    start_date: str
    end_date: str
    label: str
    label_ar: str


class BriefSections(_Out):
    """The brief in short lines, for the app's preview screen. Written by code from `content`; values as printed."""
    allergies_and_conditions: list[str]
    active_medications: list[str]
    recent_key_labs: list[str]
    suggested_questions_for_doctor: list[str]


class VisitBriefResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    stage: Literal["preview", "final"] = Field(description=(
        "preview: new suggested questions the patient has not approved; the PDF says so. The app shows the "
        "preview, then calls again with patient.approved_suggestions for the final PDF to download or share."))
    time_window: WindowOut
    language: Lang
    brief_sections: BriefSections
    suggested_questions: list[Suggestion]
    notice: str = ("Organised from the patient's documents. Values copied as printed; not compared with reference "
                   "ranges. Not medical advice.")
    content: BriefContent
    pdf_base64: str
    pages: int
    page_count: int


class ErrorResponse(_Out):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class HealthResponse(_Out):
    status: Literal["ok"] = "ok"
    version: str
