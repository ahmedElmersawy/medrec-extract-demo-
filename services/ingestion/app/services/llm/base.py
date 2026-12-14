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


class LLMAllergy(_LLM):
    substance: str | None = Field(description="What the patient is allergic to or intolerant of, as printed.")
    reactions: str | None = Field(description="The reaction(s) printed with it (e.g. 'rash'), else null.")
    page: int = Field(ge=1)


class LLMCondition(_LLM):
    name: str | None = Field(description="The diagnosis or medical condition the patient has, as printed.")
    onset: str | None = Field(description="When it started, as printed with it (e.g. 'since 2015'), else null.")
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
    allergies: list[LLMAllergy] = Field(default_factory=list, description="Allergies and intolerances the document "
                                        "states the patient has. Empty when none are stated.")
    conditions: list[LLMCondition] = Field(default_factory=list, description="Diagnoses and medical conditions "
                                           "the document states the patient has. Empty when none are stated.")
    page_texts: list[LLMPageText] = Field(default_factory=list,
                                          description="Full transcription per page, only when requested.")


# ---- v1 profile: the model is asked ONLY for the spec's small JSON fields (+ page, + the printed date,
# which the service needs to compute report_date). Converted to the full internal LLMExtraction afterwards.

class LLMLabV1(_LLM):
    test_name: str | None = Field(description="Test name exactly as printed (keep Arabic as Arabic).")
    value: str | None = Field(description="Result exactly as printed, incl. '<', '>' and Arabic-Indic digits.")
    unit: str | None
    reference_range: str | None = Field(description="Reference range exactly as printed.")
    page: int = Field(ge=1)


class LLMMedicationV1(_LLM):
    name: str | None
    dosage: str | None = Field(description="Strength/dose as printed, e.g. '200 mg', '2 puffs'.")
    frequency: str | None = Field(description="As printed, e.g. '1+0+1', '١×٣', 'twice daily'.")
    page: int = Field(ge=1)


class LLMExtractionV1(_LLM):
    document_type: Literal["laboratory_report", "prescription", "radiology_report", "discharge_summary", "other"]
    organization: str | None = Field(description="Issuing lab/hospital/clinic as printed (both scripts if bilingual).")
    report_date_original: str | None = Field(description="Report date exactly as printed (Hijri stays Hijri).")
    labs: list[LLMLabV1]
    medications: list[LLMMedicationV1]
    page_texts: list[LLMPageText] = Field(default_factory=list,
                                          description="Full transcription per page, only when requested.")

    def to_full(self) -> LLMExtraction:
        return LLMExtraction(
            document_type=self.document_type, language=None, organization=self.organization,
            report_date_original=self.report_date_original, handwriting_present=False,
            labs=[LLMLab(**x.model_dump(), flag=None) for x in self.labs],
            medications=[LLMMedication(**x.model_dump(), route=None, duration=None, instructions=None)
                         for x in self.medications],
            page_texts=self.page_texts)


PROFILES = ("v1", "v1.1")


def parse_extraction(data: object, profile: str) -> LLMExtraction:
    """Validate the model's JSON against the profile's schema and return the full internal object."""
    if profile == "v1":
        return LLMExtractionV1.model_validate(data).to_full()
    return LLMExtraction.model_validate(data)


@dataclass
class Usage:
    model: str  # the model that actually answered
    input_tokens: int = 0
    output_tokens: int = 0  # includes thinking tokens where the provider bills them as output
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    thinking_tokens: int | None = None  # only where the provider reports it separately (Gemini, OpenAI)
    stop_reason: str | None = None
    retries: int = 0  # validation retries + provider retries we perform ourselves
    ttft_ms: float | None = None  # time to first streamed event (Anthropic); None where not streamed
    model_requested: str = ""


@dataclass
class LLMCallResult:
    extraction: LLMExtraction
    usage: Usage
    retried: bool = False  # output failed validation once and was retried
    latency_ms: float = 0.0
    used_backup: bool = False  # the main model failed; the backup model (FALLBACK_*) answered


@dataclass
class CallContext:
    request_id: str
    doc_sha256: str
    include_raw_text: bool
    profile: str = "v1.1"  # which JSON the model is asked for: "v1" (spec, small) or "v1.1" (full)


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
