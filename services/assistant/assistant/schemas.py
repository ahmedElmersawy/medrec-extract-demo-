"""Requests and responses of POST /api/v1/ai/chat, /record-summary, /rag/index-pages and /rag/embed-query.

The record is the answer of the record service (POST /api/v1/ai/build-record), sent as it was returned; it is
read leniently (unknown fields ignored). The backend stores the record, the chat and the page-search index; this
service keeps nothing.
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


UserId = Annotated[str, Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9._:@-]+$")]
DocId = Annotated[str, Field(min_length=1, max_length=200)]


class Passage(BaseModel):
    """A page-text chunk the backend found for this patient in its own index (from /rag/index-pages)."""

    model_config = ConfigDict(extra="ignore")  # the backend may send back its stored row (embedding, score...)

    chunk_id: str = Field(max_length=300)
    user_id: UserId = Field(description="Must equal the request's user_id; otherwise the passage is dropped.")
    document_id: DocId
    page: int | None = Field(None, ge=1)
    date: str | None = Field(None, max_length=40)
    title: str | None = Field(None, max_length=200)
    text: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=500)
    language: Literal["ar", "en"] = Field(description="The language of the answer.")
    record: InRecord = Field(description="The patient's record, as the record service returned it.")
    history: Annotated[list[Turn], Field(max_length=6)] = Field(
        default_factory=list, description="Up to the last 6 turns of this chat, oldest first.")
    user_id: UserId | None = Field(None, description="The patient's id in the backend. Needed with passages.")
    passages: Annotated[list[Passage], Field(max_length=8)] = Field(
        default_factory=list, description=(
            "Up to 8 page-text chunks the backend found for this patient's question in its own index, best "
            "first. A passage whose user_id differs from the request's (or sent without a user_id) is dropped "
            "and the answer carries the warning passage_dropped."))


# ---------- page search: index a document's pages, embed a question ----------


class PageText(BaseModel):
    model_config = ConfigDict(extra="forbid")

    page: int = Field(ge=1, le=2000)
    text: str = Field(max_length=30_000)


class IndexPagesRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: UserId
    document_id: DocId
    date: str | None = Field(None, max_length=40, description="The document's date (ISO), copied to every chunk.")
    title: str | None = Field(None, max_length=200, description="e.g. 'Chest X-ray report', copied to every chunk.")
    pages: Annotated[list[PageText], Field(min_length=1, max_length=200)] = Field(
        description="The document's page texts (Layer 0 v1.1 page_texts). Only free text needs indexing: the "
                    "record already holds every result, medicine, allergy and condition.")


class Chunk(BaseModel):
    model_config = ConfigDict(extra="forbid")

    chunk_id: str = Field(description="document_id:p<page>:<n>, stable for the same input.")
    user_id: str
    document_id: str
    page: int
    n: int = Field(description="Position of the chunk on its page, from 1.")
    date: str | None
    title: str | None
    text: str = Field(description="The page text of this chunk, unchanged (the embedding was made from it with "
                                  "names and ID numbers masked).")
    embedding: list[float]


class EmbeddingInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str
    dims: int


class IndexPagesResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["success"] = "success"
    request_id: str
    user_id: str
    document_id: str
    embedding: EmbeddingInfo
    chunks: list[Chunk]
    warnings: list[str] = Field(description="e.g. empty_pages, too_many_chunks.")


class EmbedQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1, max_length=500)


class EmbedQueryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["success"] = "success"
    request_id: str
    embedding: EmbeddingInfo
    vector: list[float]


# ---------- output ----------

AnswerType = Literal["from_record", "not_in_record", "needs_doctor", "chat", "urgent", "unavailable"]


class _Out(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Citation(_Out):
    n: int = Field(description="The number shown in the answer as [n].")
    document_id: str
    document_type: str | None
    organization: str | None
    date: str | None = Field(description="The document's date (ISO), or null when it has none.")
    page: int | None = Field(description="The page the fact was read from, when known.")
    title: str | None = Field(None, description="The title the backend gave the page text, for page-text facts.")


class ModelInfo(_Out):
    provider: str
    model: str | None


class ChartPoint(_Out):
    date: str | None
    value: str = Field(description="As printed.")
    number: float | None = Field(description="The value as a number, for drawing; null when it is not one "
                                             "(\"< 5\", \"negative\"): the point is listed but not drawn.")
    flag: str | None = Field(None, description="The flag printed on the report, if any.")
    citations: list[int] = Field(description="The numbers n of the citations for this point.")


class Chart(_Out):
    kind: Literal["test", "vital"]
    name: str
    unit: str | None
    reference_range: str | None = Field(description="The range printed with the latest result, as printed.")
    points: list[ChartPoint]


class ResultRow(_Out):
    """One test result in an answer, drawn from the document: never from the model's text."""
    test: str = Field(description="The test name as printed in the document.")
    value: str = Field(description="The value as printed in the document.")
    unit: str | None
    reference_range: str | None
    printed_flag: str | None = Field(description="The flag exactly as printed (H, L...), or null.")
    date: str | None
    document_id: str
    page: int | None
    citation: int = Field(description="The [n] of this result's source in citations.")
    checked: Literal["matched", "corrected", "not_listed"] = Field(description=(
        "matched: the model's value and unit were the document's. corrected: they were not, or a sentence "
        "wrote another number; the document's value is shown and the mismatch was logged. not_listed: the "
        "model did not list it; the value shown is the document's."))


class AnswerBlock(_Out):
    kind: Literal["text", "results", "unconfirmed"] = Field(description=(
        "text: checked sentences with [n] marks. results: result rows from the documents. unconfirmed: a "
        "sentence whose number could not be confirmed against its document was removed; the fixed text says "
        "so and `citations` are the documents to open."))
    text: str | None = None
    results: list[ResultRow] = Field(default_factory=list)
    citations: list[int] = Field(default_factory=list)


class ChatResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    language: Literal["ar", "en"]
    answer_type: AnswerType = Field(description=(
        "from_record: answered from the record, every sentence cited (also the record summary and charts). "
        "not_in_record: the record does not say. needs_doctor: a question only a doctor (or pharmacist) can answer "
        "(what a result means, diagnosis, treatment, doses, side effects): a fixed sentence saying so, plus what the "
        "documents say about the test or medicine named, written by code and cited. chat: small talk or a request "
        "the app cannot do (book an appointment), a fixed reply. urgent: danger words, fixed urgent-care message "
        "(checked by code before anything else). unavailable: no checked answer (no consent, model failed, or "
        "the answer failed a safety check)."))
    answer: str = Field(description="Plain text. Citation numbers [n] are added by code after each sentence.")
    citations: list[Citation]
    warnings: list[str] = Field(description="e.g. source_needs_review, record_cut, no_patient_consent.")
    medical_disclaimer: str
    model: ModelInfo
    chart: Chart | None = Field(None, description=(
        "When the patient asked for a graph or how a result changed: the results of one test (or one vital), "
        "oldest first, chosen by code from the record. The app draws it; the answer text lists the same points."))
    blocks: list[AnswerBlock] = Field(default_factory=list, description=(
        "A model answer laid out in order: text, result rows and unconfirmed notes. `answer` is the same "
        "content as plain text. Empty for answers written by code (urgent, not found, chart...)."))


# ---------- record summary ----------


class RecordSummaryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Literal["ar", "en"] = Field(description="The language of the summary.")
    record: InRecord = Field(description="The patient's record, as the record service returned it.")


SectionKind = Literal["overview", "allergies", "conditions", "medicines", "tests", "vitals"]


class SummarySentence(_Out):
    text: str = Field(description="Plain text, without citation marks.")
    citations: list[int] = Field(description="The numbers n of the citations this sentence rests on.")


class SummarySection(_Out):
    kind: SectionKind
    title: str = Field(description="Fixed title in the summary's language.")
    sentences: list[SummarySentence]


class RecordSummaryResponse(_Out):
    status: Literal["success"] = "success"
    request_id: str
    language: Literal["ar", "en"]
    summary_type: Literal["ai", "code", "empty"] = Field(description=(
        "ai: worded by the model and every sentence checked by code. code: written by code from fixed templates "
        "(no AI consent, the model failed, or its wording failed a check). empty: the record has no documents."))
    sections: list[SummarySection] = Field(description="In this order when present: overview, allergies, "
                                                       "conditions, medicines, tests, vitals.")
    summary: str = Field(description="All sections as plain text, citation numbers [n] after each sentence.")
    citations: list[Citation]
    warnings: list[str] = Field(description="e.g. summary_cut, source_needs_review, no_patient_consent, "
                                            "ai_unavailable, summary_failed_checks.")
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
    region: str = Field(description="The deployment's region (REGION): SA, AE or US. It sets the emergency numbers.")
    provider: str
    model: str | None
    provider_fallback_to_mock: bool
    embedding: EmbeddingInfo
    embedding_fallback_to_mock: bool
