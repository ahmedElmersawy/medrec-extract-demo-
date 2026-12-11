"""(1) What the model must return (strict JSON schema) and (2) the API answer. Facts are copied with an evidence
quote; `explanations` are written by AI and kept apart (docs/DESIGN_scribe.md, S4-S6)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["doctor", "patient", "companion", "other", "unknown"]
MedContext = Literal["prescribed", "continued", "changed", "stopped", "mentioned"]
EVIDENCE = "A short quote (3-25 words) copied EXACTLY from the transcript where this was said."


class _M(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------- model output (both approaches)

class LLMSpeaker(_M):
    label: str = Field(description="Speaker label as given in the transcript (e.g. A, B, S1).")
    role: Role


class LLMText(_M):
    text: str = Field(description="As said; short.")
    evidence: str = Field(description=EVIDENCE)


class LLMMedication(_M):
    name: str = Field(description="Medicine name in English spelling, Latin letters (e.g. 'Panadol', 'Omeprazole'), "
                                  "even when said in Arabic.")
    dosage: str | None = Field(description="Strength / dose only if said, e.g. '40 mg'. Else null.")
    frequency: str | None = Field(description="Only if said. Else null.")
    route: str | None = Field(description="Only if said (by mouth, injection, eye drops...). Else null.")
    duration: str | None = Field(description="Only if said, e.g. '14 days'. Else null.")
    instructions: str | None = Field(description="Only if said, e.g. 'before breakfast'. Else null.")
    context: MedContext = Field(description="prescribed = started at this visit; continued; changed (dose/time "
                                            "changed); stopped; mentioned = the patient says they take it. Only "
                                            "THIS patient's medicines.")
    evidence: str = Field(description=EVIDENCE)


class LLMTest(_M):
    name: str = Field(description="Lab or imaging test the doctor ORDERED at this visit (not a past result), in "
                                  "English, Latin letters, even when said in Arabic. One test per item (e.g. "
                                  "'Vitamin D', 'Ferritin', 'Ultrasound').")
    evidence: str = Field(description=EVIDENCE)


class LLMTerm(_M):
    term: str = Field(description="A medical word or name that was said in the visit.")
    simple_explanation: str = Field(description="One or two plain sentences. No advice, no doses.")


class LLMVisit(_M):
    speakers: list[LLMSpeaker]
    visit_title: str | None = Field(description="Short title, e.g. 'Stomach pain visit'. In the summary language.")
    chief_complaint: LLMText | None
    preliminary_assessment: LLMText | None = Field(description="Only what the doctor said. Never your own diagnosis.")
    medications: list[LLMMedication]
    ordered_tests: list[LLMTest]
    lifestyle_and_followup: list[LLMText] = Field(description="Instructions and follow-up the doctor gave.")
    patient_summary: str = Field(description="Plain-language summary of the visit in the summary language. Only "
                                             "what was said. No new advice.")
    simplified_terms: list[LLMTerm]


class LLMSegment(_M):
    speaker: str = Field(description="S1, S2, ... one label per distinct voice.")
    text: str = Field(description="Verbatim, in the language and script spoken.")


class LLMAudioVisit(_M):
    """Approach A: the audio model also writes the transcript."""
    language: Literal["ar", "en", "mixed"]
    transcript: list[LLMSegment]
    visit: LLMVisit


# ---------------------------------------------------------------- API answer

class Medication(_M):
    name: str
    dosage: str | None
    frequency: str | None
    route: str | None
    duration: str | None
    instructions: str | None
    context: MedContext
    evidence: str
    speaker_role: Role


class OrderedTest(_M):
    name: str
    evidence: str


class Instruction(_M):
    text: str
    evidence: str


class Term(_M):
    term: str
    simple_explanation: str


class Explanations(_M):
    language: Literal["ar", "en"]
    patient_summary: str
    simplified_terms: list[Term]
    notice: str


class Segment(_M):
    speaker: str
    role: Role
    start: float | None = None
    end: float | None = None
    text: str


class Transcript(_M):
    segments: list[Segment]
    raw_transcript: str


class UnverifiedItem(_M):
    kind: Literal["medication", "ordered_test", "instruction", "chief_complaint", "preliminary_assessment"]
    text: str
    evidence: str = Field(description="The model's quote that was NOT found in the transcript (masked), so a person "
                          "can see why the item was removed.")


class Processing(_M):
    approach: Literal["A", "B"]
    stt_provider: str | None
    stt_model: str | None
    llm_provider: str
    llm_model: str | None
    audio_seconds: float | None
    stt_ms: int | None
    llm_ms: int
    total_ms: int
    input_tokens: int
    output_tokens: int
    mock: bool = Field(description="True when a stand-in model answered (no real AI was used).")


class ConsultationResponse(_M):
    status: Literal["success"] = "success"
    request_id: str
    consultation_id: str | None
    language: Literal["ar", "en", "mixed"]
    visit_title: str | None
    chief_complaint: str | None
    preliminary_assessment: str | None
    medications: list[Medication]
    ordered_tests: list[OrderedTest]
    lifestyle_and_followup: list[Instruction]
    explanations: Explanations
    transcript: Transcript | None
    unverified_items: list[UnverifiedItem] = Field(
        description="Items the model returned whose quote is not in the transcript: removed from the facts.")
    needs_review: bool
    review_reasons: list[str]
    warnings: list[str]
    processing: Processing


class ConsultationURLRequest(_M):
    audio_url: str = Field(max_length=4096)
    consent_confirmed: bool = False
    consultation_id: str | None = Field(default=None, max_length=128)
    language_hint: Literal["ar", "en", "auto"] = "auto"
    summary_language: Literal["ar", "en", "auto"] = "auto"
    include_transcript: bool = True
    approach: Literal["A", "B"] | None = None


class ErrorResponse(_M):
    status: Literal["error"] = "error"
    error_code: str
    message: str
    request_id: str


class HealthResponse(_M):
    status: Literal["ok"] = "ok"
    version: str
    approach: str
    stt_provider: str
    llm_provider: str
    audio_provider: str
