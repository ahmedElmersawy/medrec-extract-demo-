"""Provider interface + the schema the LLM must fill (structured output, validated by Pydantic).

The LLM schema is extraction-only: no normal/abnormal judgement, no confidence, no summary.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class _LLM(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LLMLab(_LLM):
    test_name: str | None = Field(description="Test name exactly as printed (keep Arabic as Arabic).")
    value: str | None = Field(description="Result exactly as printed, incl. '<', '>' and Arabic-Indic digits.")
    unit: str | None
    reference_range: str | None = Field(description="Reference range exactly as printed.")
    flag: str | None = Field(description="Flag printed next to the result (H, L, *, ↑...), else null. Never infer.")
    page: int = Field(ge=1)


class LLMMedication(_LLM):
    name: str | None
    dosage: str | None = Field(description="Strength/dose as printed, e.g. '200 mg', '2 puffs'.")
    route: str | None = Field(description="As printed or as clearly stated (oral, inhaled, eye drops, IM...), else null.")
    frequency: str | None = Field(description="As printed, e.g. '1+0+1', '١×٣', 'twice daily'.")
    duration: str | None = Field(description="As printed, e.g. 'for 7 days', 'مستمر / continue'.")
    instructions: str | None
    page: int = Field(ge=1)


class LLMPageText(_LLM):
    page: int = Field(ge=1)
    text: str


class LLMExtraction(_LLM):
    document_type: Literal["laboratory_report", "prescription", "radiology_report", "discharge_summary", "other"]
    language: Literal["ar", "en", "mixed"] | None
    organization: str | None = Field(description="Issuing lab/hospital/clinic as printed (both scripts if bilingual).")
    report_date_original: str | None = Field(description="Report date exactly as printed (Hijri stays Hijri).")
    handwriting_present: bool = Field(description="True if any extracted field is handwritten.")
    labs: list[LLMLab]
    medications: list[LLMMedication]
    page_texts: list[LLMPageText] = Field(default_factory=list,
                                          description="Full transcription per page, only when requested.")


@dataclass
class Usage:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0


@dataclass
class LLMCallResult:
    extraction: LLMExtraction
    usage: Usage
    retried: bool = False  # output failed validation once and was retried
    latency_ms: float = 0.0


@dataclass
class CallContext:
    request_id: str
    doc_sha256: str
    include_raw_text: bool


@dataclass
class TextInput:
    source: Literal["docx", "pdf"]
    pages: list[tuple[int, str]]  # (page number, text)


@dataclass
class ImageInput:
    pages: list[tuple[int, bytes, str]] = field(default_factory=list)  # (page number, bytes, media type)


class LLMProvider(ABC):
    name: str
    text_model: str
    vision_model: str

    @abstractmethod
    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult: ...

    @abstractmethod
    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult: ...
