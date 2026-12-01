"""Shared output schema (all four approaches return DocumentExtraction).

Two layers:
  * LLM-facing models (`LLMLabItem`, `LLMExtraction`): ONLY what a model must read off the
    page: raw strings, page, cell/box reference. No numbers, flags, dates or canonical names.
  * Final models (`LabResult`, `DocumentExtraction`): everything derived by deterministic code.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

SourceMethod = Literal[
    "native_text", "vision_llm", "ocr_azure", "ocr_google", "ocr_textract", "ocr_paddle", "ocr_docling"
]
Approach = Literal["a1_native", "a2_vision", "a3_ocr", "a4_hybrid"]
FlagComputed = Literal["low", "normal", "high", "unknown"]


class BBox(BaseModel):
    page: int = Field(ge=1)  # 1-based
    x0: float = Field(ge=0, le=1)  # normalized 0-1 page coordinates, origin top-left
    y0: float = Field(ge=0, le=1)
    x1: float = Field(ge=0, le=1)
    y1: float = Field(ge=0, le=1)
    approximate: bool = False  # True when coordinates were estimated by a vision model


class LabResult(BaseModel):
    test_name_raw: str
    test_name_canonical: str | None
    value_raw: str
    value_numeric: float | None  # parsed by CODE
    value_qualifier: str | None = None  # "<", "<=", ">", ">=" kept separate from the number
    value_parse_rules: list[str] = Field(default_factory=list)  # normalization rules applied
    unit_raw: str | None
    ref_range_raw: str | None
    ref_low: float | None
    ref_high: float | None
    flag_printed: str | None
    flag_computed: FlagComputed
    page: int
    bbox: BBox | None
    source_cell: str | None = None  # table cell id when the method provides one, e.g. "p1:t0:r3:c1"
    source_method: SourceMethod
    model_confidence: float | None = None  # stored, NOT trusted
    needs_review: bool
    review_reasons: list[str] = Field(default_factory=list)


class PageTrace(BaseModel):
    page: int
    route: str  # e.g. "native_text", "ocr", "vision", "blank", "no_text_layer"
    methods: list[str] = Field(default_factory=list)
    escalated: bool = False
    escalation_reasons: list[str] = Field(default_factory=list)
    signals: dict[str, float | int | str | bool | None] = Field(default_factory=dict)  # classifier signals
    timings_ms: dict[str, float] = Field(default_factory=dict)  # stage -> ms
    llm_model: str | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_input_tokens: int = 0
    cache_creation_input_tokens: int = 0
    llm_calls: int = 0
    llm_cache_hit: bool = False  # served from the on-disk request cache (not re-paid)
    ocr_provider: str | None = None
    ocr_pages_billed: int = 0
    cost_llm_usd: float = 0.0
    cost_ocr_usd: float = 0.0
    notes: list[str] = Field(default_factory=list)


class DocumentExtraction(BaseModel):
    document_id: str
    file_sha256: str
    approach: Approach | None = None
    report_date_raw: str | None = None
    collection_date_raw: str | None = None
    report_date: str | None  # ISO 8601, parsed by code
    collection_date: str | None
    lab_name: str | None
    results: list[LabResult]
    pages: list[PageTrace]
    page_count: int = 0
    document_review_reasons: list[str] = Field(default_factory=list)
    schema_valid: bool
    errors: list[str] = Field(default_factory=list)  # fail-closed error codes, never document text


# ---------------------------------------------------------------- LLM-facing (read-only fields)


class LLMLabItem(BaseModel):
    """One lab row exactly as printed. Strings are copied verbatim, never converted."""

    model_config = ConfigDict(extra="forbid")

    test_name_raw: str = Field(description="Test name exactly as printed (keep Arabic as Arabic).")
    value_raw: str = Field(description="Result exactly as printed, including '<', '>', commas, Arabic digits.")
    unit_raw: str | None = Field(description="Unit exactly as printed, or null if none is printed.")
    ref_range_raw: str | None = Field(description="Reference range exactly as printed, or null.")
    flag_printed: str | None = Field(description="Flag printed next to the value (e.g. H, L, *), or null.")
    page: int = Field(description="1-based page number where the value is printed.")
    source_ref: str | None = Field(
        description="Identifier of the line/row/cell the value came from, as given in the input (e.g. 'L12' or 'p1:t0:r3'), or null."
    )


class LLMLabItemWithBox(LLMLabItem):
    """Vision variant: may also return an approximate box (normalized 0-1, top-left origin)."""

    box: list[float] | None = Field(
        description="Approximate [x0, y0, x1, y1] of the value cell in 0-1 page coordinates, or null."
    )


class LLMExtraction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report_date_raw: str | None = Field(description="Report/result date exactly as printed, or null.")
    collection_date_raw: str | None = Field(description="Sample collection date exactly as printed, or null.")
    lab_name: str | None = Field(description="Laboratory or hospital name as printed, or null.")
    results: list[LLMLabItem]


class LLMExtractionWithBox(LLMExtraction):
    results: list[LLMLabItemWithBox]  # type: ignore[assignment]
