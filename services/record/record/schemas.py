"""Request and response of POST /api/v1/ai/build-record. Input = Layer 0 JSON (v1 or v1.1), read leniently."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

# ---------- input: Layer 0 documents ----------


class _In(BaseModel):
    model_config = ConfigDict(extra="ignore")


class InLab(_In):
    test_name: str | None = None
    value: str | None = None
    unit: str | None = None
    reference_range: str | None = None
    flag: str | None = None  # v1.1 only
    page: int | None = None  # v1.1: the page it was read from


class InMedication(_In):
    name: str | None = None
    dosage: str | None = None
    frequency: str | None = None
    route: str | None = None
    duration: str | None = None
    instructions: str | None = None
    page: int | None = None


class InVital(_In):
    name: str | None = None
    value: str | None = None
    unit: str | None = None
    measured_at: str | None = None


class InAllergy(_In):
    substance: str | None = None
    category: str | None = None
    criticality: str | None = None
    reactions: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    recorded_at: str | None = None
    page: int | None = None


class InCondition(_In):
    name: str | None = None
    category: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    onset: str | None = None
    recorded_at: str | None = None
    page: int | None = None


class InExtraction(_In):
    document_type: str = "other"
    organization: str | None = None
    report_date: str | None = None
    extraction_method: str | None = None
    labs: list[InLab] = Field(default_factory=list)
    medications: list[InMedication] = Field(default_factory=list)
    vitals: list[InVital] = Field(default_factory=list)
    allergies: list[InAllergy] = Field(default_factory=list)  # v1.1: structured files, or model-read (D125)
    conditions: list[InCondition] = Field(default_factory=list)  # v1.1: structured files, or model-read (D127)
    needs_review: bool | None = None  # v1.1 only (v1 sends it in a header the backend can store)


Channel = Literal["upload", "camera", "share", "whatsapp", "email", "fhir", "apple_health", "health_link", "other"]


class DocumentSource(BaseModel):
    """Where a document came from. Sent by the app backend, which knows how the file arrived; copied unchanged."""

    model_config = ConfigDict(extra="forbid")

    provided_by: Literal["patient", "institution"] = Field(
        "patient", description="patient: the patient uploaded, shared or forwarded it (every channel today). "
                               "institution: received directly from a hospital or lab system (future pilots).")
    channel: Channel = Field(description="How it arrived.")
    received_at: str | None = Field(default=None, max_length=32, pattern=r"^\d{4}-\d{2}-\d{2}",
                                    description="When it arrived (ISO date or date-time).")
    source_app: str | None = Field(default=None, max_length=60,
                                   description="The app or sender it came from, if known (e.g. 'Sehhaty').")


class InDocument(_In):
    document_id: str = Field(min_length=1, max_length=128)
    needs_review: bool | None = Field(default=None, description="For v1 documents: the X-Needs-Review header.")
    source: DocumentSource | None = Field(default=None, description="Where the document came from.")
    extraction: InExtraction


class BuildRecordRequest(_In):
    documents: list[InDocument] = Field(min_length=1)


class SummaryPatient(BaseModel):
    """Who the summary is about. Sent by the backend only if the patient chose to include it; never stored."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, max_length=200)
    birth_date: str | None = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    gender: Literal["male", "female", "other", "unknown"] | None = None


class PatientSummaryRequest(_In):
    documents: list[InDocument] = Field(min_length=1)
    patient: SummaryPatient | None = Field(default=None, description="Left out: the name and birth date are "
                                           "marked as withheld in the summary.")


# ---------- output: the record ----------


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TimelineDocument(_Out):
    document_id: str
    date: str | None = Field(description="The report date (ISO), or null when the document has none.")
    document_type: str
    organization: str | None
    n_labs: int
    n_medications: int
    n_vitals: int
    n_allergies: int = 0
    n_conditions: int = 0
    needs_review: bool | None
    duplicate_of: str | None = Field(default=None, description="An earlier document with exactly the same content.")
    source: DocumentSource | None = Field(default=None, description="Where it came from, as the backend sent it.")


class PageRef(_Out):
    """Where a fact was read: the document and, for scans and PDFs, the page."""
    document_id: str
    page: int = Field(ge=1)


class ResultPoint(_Out):
    date: str | None
    value: str | None = Field(description="As printed. Never converted.")
    reference_range: str | None
    flag: str | None = Field(description="The flag printed on the report, copied as printed.")
    document_ids: list[str]
    pages: list[PageRef] = Field(default_factory=list, description="The pages it was read from, when known.")


class Change(_Out):
    """Arithmetic between the two latest dated numeric results. Not a judgement."""
    from_date: str
    to_date: str
    from_value: str
    to_value: str
    difference: str
    percent: str | None = Field(description="Difference as a percent of the earlier value; null when that is 0.")
    days: int


class TestSeries(_Out):
    test_key: str = Field(description="Stable id: 'cat:<catalog id>' or 'name:<normalized name>', plus the unit.")
    name: str
    other_names: list[str] = Field(description="Other names this test was printed under.")
    catalog_id: str | None
    unit: str | None
    results: list[ResultPoint] = Field(description="Oldest first; undated results last.")
    latest: ResultPoint | None = Field(description="The most recent dated result.")
    change: Change | None
    conflicting_dates: list[str] = Field(description="Dates with different values for this test.")


class MedicationEntry(_Out):
    dosage: str | None
    frequency: str | None
    route: str | None
    duration: str | None
    instructions: str | None
    first_seen: str | None
    last_seen: str | None
    document_ids: list[str]
    pages: list[PageRef] = Field(default_factory=list, description="The pages it was read from, when known.")


class MedicationSeries(_Out):
    medication_key: str
    name: str
    other_names: list[str]
    history: list[MedicationEntry] = Field(description="Each distinct dose / frequency / route, oldest first.")
    last_seen: str | None = Field(description="Latest document date that lists it. Not proof it is taken now.")


class VitalReading(_Out):
    measured_at: str | None
    value: str | None
    document_ids: list[str] = Field(default_factory=list, description="The documents that list this reading.")


class VitalSeries(_Out):
    vital_key: str
    name: str
    unit: str | None
    readings: list[VitalReading] = Field(description="Oldest first.")
    latest: VitalReading | None


class AllergyEntry(_Out):
    """One allergy, however many documents list it. Details are the newest document's, copied as written."""
    allergy_key: str = Field(description="Stable id: the normalized substance name.")
    substance: str
    other_names: list[str] = Field(description="Other names it was written under.")
    category: str | None
    criticality: str | None = Field(description="As the source coded it (low, high...). Not judged here.")
    reactions: str | None
    clinical_status: str | None = Field(description="active, inactive, resolved, or null when not stated.")
    verification_status: str | None
    recorded_at: str | None
    last_seen: str | None = Field(description="Latest document date that lists it.")
    document_ids: list[str]
    pages: list[PageRef] = Field(default_factory=list, description="The pages it was read from, when known.")


class ConditionEntry(_Out):
    """One diagnosis or problem, however many documents list it. Details are the newest document's."""
    condition_key: str = Field(description="Stable id: the normalized name.")
    name: str
    other_names: list[str]
    category: str | None
    clinical_status: str | None = Field(description="active, resolved, remission..., or null when not stated.")
    verification_status: str | None
    onset: str | None
    recorded_at: str | None
    last_seen: str | None = Field(description="Latest document date that lists it.")
    document_ids: list[str]
    pages: list[PageRef] = Field(default_factory=list, description="The pages it was read from, when known.")


class RecordResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    notice: str = ("Merged from the patient's documents. Values are copied as printed; nothing is compared with "
                   "normal ranges. Not medical advice.")
    documents: list[TimelineDocument] = Field(description="Newest first; undated last.")
    tests: list[TestSeries] = Field(description="Most recently tested first.")
    medications: list[MedicationSeries]
    vitals: list[VitalSeries]
    allergies: list[AllergyEntry] = Field(default_factory=list, description="Not stated as inactive or resolved "
                                          "first, then by name.")
    conditions: list[ConditionEntry] = Field(default_factory=list, description="Not stated as inactive or "
                                             "resolved first, then most recently seen.")
    review_reasons: list[str]


class ErrorResponse(_Out):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class HealthResponse(_Out):
    status: Literal["ok"] = "ok"
    version: str
