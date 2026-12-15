"""Request and response of POST /api/v1/ai/chat.

The record is the answer of the record service (POST /api/v1/ai/build-record), sent as it was returned; it is
read leniently (unknown fields ignored). The backend stores the record and the chat; this service keeps nothing.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

# ---------- input: the patient record (record service output) ----------


class _In(BaseModel):
    model_config = ConfigDict(extra="ignore")


class InPage(_In):
    document_id: str
    page: int | None = None


class InDocument(_In):
    document_id: str
    date: str | None = None
    document_type: str | None = None
    organization: str | None = None
    needs_review: bool | None = None


class InPoint(_In):
    date: str | None = None
    value: str | None = None
    reference_range: str | None = None
    flag: str | None = None
    document_ids: list[str] = Field(default_factory=list)
    pages: list[InPage] = Field(default_factory=list)


class InChange(_In):
    from_date: str
    to_date: str
    from_value: str
    to_value: str
    difference: str
    percent: str | None = None
    days: int | None = None


class InTest(_In):
    name: str
    other_names: list[str] = Field(default_factory=list)
    unit: str | None = None
    results: list[InPoint] = Field(default_factory=list)
    change: InChange | None = None


class InMedEntry(_In):
    dosage: str | None = None
    frequency: str | None = None
    route: str | None = None
    duration: str | None = None
    instructions: str | None = None
    first_seen: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)
    pages: list[InPage] = Field(default_factory=list)


class InMedication(_In):
    name: str
    other_names: list[str] = Field(default_factory=list)
    history: list[InMedEntry] = Field(default_factory=list)


class InReading(_In):
    measured_at: str | None = None
    value: str | None = None
    document_ids: list[str] = Field(default_factory=list)


class InVital(_In):
    name: str
    unit: str | None = None
    readings: list[InReading] = Field(default_factory=list)


class InAllergy(_In):
    substance: str
    other_names: list[str] = Field(default_factory=list)
    category: str | None = None
    criticality: str | None = None
    reactions: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    recorded_at: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)
    pages: list[InPage] = Field(default_factory=list)


class InCondition(_In):
    name: str
    other_names: list[str] = Field(default_factory=list)
    category: str | None = None
    clinical_status: str | None = None
    verification_status: str | None = None
    onset: str | None = None
    recorded_at: str | None = None
    last_seen: str | None = None
    document_ids: list[str] = Field(default_factory=list)
    pages: list[InPage] = Field(default_factory=list)


class InRecord(_In):
    documents: list[InDocument] = Field(default_factory=list)
    tests: list[InTest] = Field(default_factory=list)
    medications: list[InMedication] = Field(default_factory=list)
    vitals: list[InVital] = Field(default_factory=list)
    allergies: list[InAllergy] = Field(default_factory=list)
    conditions: list[InCondition] = Field(default_factory=list)


class Turn(BaseModel):
    """An earlier turn of this chat, sent by the backend (which stores the chat). Only helps the model read a
    follow-up question; never a source of facts."""

    model_config = ConfigDict(extra="forbid")

    role: Literal["patient", "assistant"]
    text: str = Field(max_length=2000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=500)
    language: Literal["ar", "en"] = Field(description="The language of the answer.")
    record: InRecord = Field(description="The patient's record, as the record service returned it.")
    history: Annotated[list[Turn], Field(max_length=6)] = Field(
        default_factory=list, description="Up to the last 6 turns of this chat, oldest first.")


# ---------- output ----------

AnswerType = Literal["from_record", "not_in_record", "refused", "urgent", "unavailable"]


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Citation(_Out):
    n: int = Field(description="The number shown in the answer as [n].")
    document_id: str
    document_type: str | None
    organization: str | None
    date: str | None = Field(description="The document's date (ISO), or null when it has none.")
    page: int | None = Field(description="The page the fact was read from, when known.")


class ModelInfo(_Out):
    provider: str
    model: str | None


class ChatResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    language: Literal["ar", "en"]
    answer_type: AnswerType = Field(description=(
        "from_record: answered from the record, every sentence cited. not_in_record: the record does not say. "
        "refused: a diagnosis, judgement or treatment question. urgent: danger words, fixed urgent-care message "
        "(checked by code before anything else). unavailable: no checked answer (no consent, model failed, or "
        "the answer failed a safety check)."))
    answer: str = Field(description="Plain text. Citation numbers [n] are added by code after each sentence.")
    citations: list[Citation]
    warnings: list[str] = Field(description="e.g. source_needs_review, record_cut, no_patient_consent.")
    medical_disclaimer: str
    model: ModelInfo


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
