"""Internal extraction result. The engine produces this; `app/mapper.py` turns it into the public
JSON. Nothing here is part of the API contract."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

DocType = Literal["laboratory_report", "prescription", "radiology_report", "discharge_summary", "other"]
Lang = Literal["ar", "en", "mixed"]
BranchName = Literal["docx_text", "pdf_text", "vision", "fhir", "apple_health", "health_link", "skipped"]
STRUCTURED = ("fhir", "apple_health", "health_link")  # read by code, no LLM call


@dataclass
class PageRoute:
    page: int
    branch: BranchName
    reason: str
    signals: dict[str, float | int | str] = field(default_factory=dict)  # numbers only, never text


@dataclass
class Lab:
    test_name: str | None
    value: str | None
    unit: str | None
    reference_range: str | None
    flag: str | None
    page: int


@dataclass
class Medication:
    name: str | None
    dosage: str | None
    route: str | None
    frequency: str | None
    duration: str | None
    instructions: str | None
    page: int


@dataclass
class Vital:
    """A body measurement from a structured source (FHIR vital signs, Apple Health): never from a model."""
    name: str | None
    value: str | None
    unit: str | None
    measured_at: str | None  # as written in the source (ISO date-time)


@dataclass
class Allergy:
    """An allergy or intolerance, as written in the source: from a structured file (FHIR AllergyIntolerance), or
    read by the model from a page (then only substance, reactions and page are set, and the document is flagged
    for review). Codes (status, criticality, category) are FHIR codes."""
    substance: str | None
    category: str | None  # food | medication | environment | biologic, comma-separated when several
    criticality: str | None  # low | high | unable-to-assess
    reactions: str | None  # the manifestations, "; "-separated
    clinical_status: str | None  # active | inactive | resolved
    verification_status: str | None  # unconfirmed | presumed | confirmed
    recorded_at: str | None
    page: int | None = None  # set when a model read it from a page; None for structured files


@dataclass
class Condition:
    """A diagnosis or problem, as written in the source: from a structured file (FHIR Condition), or read by the
    model from a page (then only name, onset and page are set, and the document is flagged for review)."""
    name: str | None
    category: str | None  # problem-list-item | encounter-diagnosis | health-concern, comma-separated
    clinical_status: str | None  # active | recurrence | relapse | inactive | remission | resolved
    verification_status: str | None  # unconfirmed | provisional | differential | confirmed
    onset: str | None
    recorded_at: str | None
    page: int | None = None  # set when a model read it from a page; None for structured files


@dataclass
class CallStats:
    branch: BranchName
    pages: list[int]
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    latency_ms: float = 0.0
    retried: bool = False
    model_requested: str = ""
    thinking_tokens: int | None = None
    stop_reason: str | None = None
    retries: int = 0
    ttft_ms: float | None = None


@dataclass
class ExtractionResult:
    source_kind: str  # pdf | docx | image kind
    page_count: int
    routes: list[PageRoute]
    document_type: DocType = "other"
    language: Lang | None = None
    organization: str | None = None
    report_date_original: str | None = None
    report_date_iso: str | None = None
    handwriting_present: bool = False
    labs: list[Lab] = field(default_factory=list)
    medications: list[Medication] = field(default_factory=list)
    vitals: list[Vital] = field(default_factory=list)
    allergies: list[Allergy] = field(default_factory=list)
    conditions: list[Condition] = field(default_factory=list)
    page_texts: dict[int, str] = field(default_factory=dict)
    identifiers_masked: int = 0  # how many personal identifiers were removed from the text sent to the model
    calls: list[CallStats] = field(default_factory=list)
    provider: str = ""
    review_reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    timings_ms: dict[str, float] = field(default_factory=dict)  # per processing stage
    page_images: list[dict] = field(default_factory=list)  # {page, width_px, height_px, dpi, image_bytes}

    @property
    def retried(self) -> bool:
        return any(c.retried for c in self.calls)
