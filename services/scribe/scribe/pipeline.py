"""Audio -> checked visit JSON (approach A or B), then the code checks of S5-S7. No disk, no audio in logs."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Protocol

from scribe import logs, pii
from scribe.audio import Audio
from scribe.config import Settings
from scribe.errors import ServiceError
from scribe.mock import MockAudio, MockLLM, MockSTT
from scribe.providers import (
    AnthropicLLM,
    AudioResult,
    ElevenLabsSTT,
    GeminiAudio,
    Http,
    LLMResult,
    OpenAICompatLLM,
    OpenAISTT,
    Seg,
    STTResult,
    _secret,
)
from scribe.schemas import (
    ConsultationResponse,
    Explanations,
    Instruction,
    LLMVisit,
    Medication,
    OrderedTest,
    Processing,
    Segment,
    Term,
    Transcript,
    UnverifiedItem,
)
from scribe.textmatch import find, norm, numbers

NOTICE = {
    "ar": "كُتب هذا الملخص وشرح المصطلحات بالذكاء الاصطناعي من تسجيل الزيارة لمساعدتك على الفهم. ليس نصيحة طبية؛ "
          "اسأل طبيبك إذا لم يكن شيء واضحًا.",
    "en": "This summary and the word explanations were written by AI from the visit recording to help you understand "
          "it. It is not medical advice; ask your doctor if anything is unclear.",
}


class STT(Protocol):
    name: str
    def transcribe(self, audio: Audio, language_hint: str) -> STTResult: ...


class LLM(Protocol):
    name: str
    def structure(self, transcript: str, summary_language: str, diarized: bool) -> LLMResult: ...


class AudioLLM(Protocol):
    name: str
    def process(self, audio: Audio, summary_language: str, language_hint: str) -> AudioResult: ...


@dataclass
class Providers:
    stt: Any
    llm: Any
    audio: Any


def _need(value: str, what: str) -> str:
    if not value:
        raise ServiceError("provider_not_configured", f"{what} is not set.")
    return value


def build_providers(s: Settings, http: Http | None = None, anthropic_client: Any = None) -> Providers:
    """Lazy: a provider that is not configured fails only when it is used (so approach A can run without STT)."""
    http = http or Http()

    def stt() -> Any:
        if s.stt_provider == "mock":
            return MockSTT()
        if s.stt_provider == "openai":
            return OpenAISTT(s, http, base_url="https://api.openai.com/v1",
                             key=_need(_secret(s.openai_api_key), "OPENAI_API_KEY"),
                             model=s.stt_model or "gpt-4o-transcribe-diarize")
        if s.stt_provider == "openai_compatible":
            return OpenAISTT(s, http, base_url=_need(s.stt_base_url, "SCRIBE_STT_BASE_URL"),
                             key=_need(_secret(s.stt_api_key), "SCRIBE_STT_API_KEY"),
                             model=_need(s.stt_model, "SCRIBE_STT_MODEL"))
        return ElevenLabsSTT(s, http, key=_need(_secret(s.elevenlabs_api_key), "ELEVENLABS_API_KEY"),
                             model=s.stt_model or "scribe_v2")

    def llm() -> Any:
        if s.llm_provider == "mock":
            return MockLLM()
        if s.llm_provider == "anthropic":
            return AnthropicLLM(s, model=_need(s.llm_model, "SCRIBE_LLM_MODEL"), client=anthropic_client)
        key = _secret(s.llm_api_key) or _secret(s.openai_api_key)
        return OpenAICompatLLM(s, http, base_url=s.llm_base_url, key=_need(key, "SCRIBE_LLM_API_KEY"),
                               model=_need(s.llm_model, "SCRIBE_LLM_MODEL"))

    def audio() -> Any:
        if s.audio_provider == "mock":
            return MockAudio()
        return GeminiAudio(s, http, key=_need(_secret(s.gemini_api_key), "GEMINI_API_KEY"),
                           model=_need(s.audio_model, "SCRIBE_AUDIO_MODEL"))

    return Providers(stt=stt, llm=llm, audio=audio)


@dataclass
class Options:
    consultation_id: str | None = None
    language_hint: str = "auto"
    summary_language: str = "auto"
    include_transcript: bool = True
    approach: str | None = None


def _language(text: str) -> tuple[str, str]:
    """(spoken language ar/en/mixed, default summary language ar/en)."""
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return "mixed", "ar"
    share = sum(1 for c in letters if "؀" <= c <= "ۿ" or "ݐ" <= c <= "ݿ") / len(letters)
    spoken = "ar" if share >= 0.85 else "en" if share <= 0.15 else "mixed"
    return spoken, ("ar" if share >= 0.4 else "en")


def process(audio: Audio, opts: Options, s: Settings, providers: Providers, request_id: str) -> ConsultationResponse:
    t0 = time.perf_counter()
    approach = (opts.approach if (opts.approach and s.allow_approach_override) else s.approach)
    stt_ms: int | None = None
    stt_name = stt_model = None
    duration: float | None = None
    if approach == "B":
        stt = providers.stt()
        t1 = time.perf_counter()
        st: STTResult = stt.transcribe(audio, opts.language_hint)
        stt_ms = round((time.perf_counter() - t1) * 1000)
        stt_name, stt_model, duration = stt.name, st.model, st.duration
        _check_length(duration, s)
        segs = [Seg(x.speaker, pii.mask(x.text), x.start, x.end) for x in st.segments if x.text.strip()]
        if not segs:
            raise ServiceError("no_speech", "No speech was found in the recording.")
        spoken, auto_lang = _language(" ".join(x.text for x in segs))
        summary_lang = auto_lang if opts.summary_language == "auto" else opts.summary_language
        llm = providers.llm()
        res: LLMResult = llm.structure("\n".join(f"{x.speaker}: {x.text}" for x in segs), summary_lang, st.diarized)
        visit, usage, llm_name, diarized = res.visit, res.usage, llm.name, st.diarized
    else:
        model = providers.audio()
        ares: AudioResult = model.process(audio, opts.summary_language, opts.language_hint)
        segs = [Seg(x.speaker, pii.mask(x.text)) for x in ares.parsed.transcript if x.text.strip()]
        if not segs:
            raise ServiceError("no_speech", "No speech was found in the recording.")
        spoken, auto_lang = _language(" ".join(x.text for x in segs))
        summary_lang = auto_lang if opts.summary_language == "auto" else opts.summary_language
        visit, usage, llm_name, diarized = ares.parsed.visit, ares.usage, model.name, True
    resp = check_visit(visit, segs, diarized=diarized, summary_lang=summary_lang, spoken=spoken, opts=opts,
                       request_id=request_id)
    is_mock = "mock" in (llm_name, stt_name if approach == "B" else llm_name)
    if is_mock:
        resp.review_reasons.append("mock_provider")
        resp.warnings.append("A stand-in model answered: this is NOT a real reading of the recording.")
        resp.needs_review = True
    resp.processing = Processing(
        approach=approach, stt_provider=stt_name, stt_model=stt_model, llm_provider=llm_name, llm_model=usage.model,
        audio_seconds=duration, stt_ms=stt_ms, llm_ms=usage.ms, total_ms=round((time.perf_counter() - t0) * 1000),
        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens, mock=is_mock)
    logs.event("consultation_processed", request_id=request_id, approach=approach, stt_provider=stt_name,
               llm_provider=llm_name, audio_bytes=len(audio.data), format=audio.format, audio_seconds=duration,
               n_segments=len(segs), n_medications=len(resp.medications), n_tests=len(resp.ordered_tests),
               n_unverified=len(resp.unverified_items), n_review=len(resp.review_reasons), stt_ms=stt_ms,
               llm_ms=usage.ms, input_tokens=usage.input_tokens, output_tokens=usage.output_tokens)
    return resp


def _check_length(duration: float | None, s: Settings) -> None:
    if duration and duration > s.max_audio_minutes * 60:
        raise ServiceError("audio_too_long", f"The recording is longer than {s.max_audio_minutes:g} minutes.")


def check_visit(visit: LLMVisit, segs: list[Seg], *, diarized: bool, summary_lang: str, spoken: str, opts: Options,
                request_id: str) -> ConsultationResponse:
    """S5/S6: keep only facts whose quote is in the transcript; flag what a person should check."""
    roles = {sp.label: sp.role for sp in visit.speakers}
    texts = [x.text for x in segs]
    all_numbers = numbers(" ".join(texts))
    reasons: list[str] = []
    warnings: list[str] = []
    unverified: list[UnverifiedItem] = []

    def flag(code: str) -> None:
        if code not in reasons:
            reasons.append(code)

    def where(quote: str, name: str | None = None) -> int | None:
        return find(pii.mask(quote), texts, name)

    def role_of(i: int) -> str:
        return roles.get(segs[i].speaker, "unknown") if diarized else "unknown"

    meds: list[Medication] = []
    for m in visit.medications:
        i = where(m.evidence, m.name)
        if i is None:
            unverified.append(UnverifiedItem(kind="medication", text=" ".join(filter(None, [m.name, m.dosage])),
                                             evidence=pii.mask(m.evidence)))
            continue
        role = role_of(i)
        if m.context == "prescribed" and role == "patient":
            flag("prescription_in_patient_speech")
        if numbers(" ".join(filter(None, [m.dosage, m.frequency, m.duration]))) - all_numbers:
            flag("number_not_in_transcript")
        meds.append(Medication(**m.model_dump(exclude={"evidence"}), evidence=pii.mask(m.evidence),
                               speaker_role=role))
    tests: list[OrderedTest] = []
    for t in visit.ordered_tests:
        if where(t.evidence, t.name) is None:
            unverified.append(UnverifiedItem(kind="ordered_test", text=t.name, evidence=pii.mask(t.evidence)))
        else:
            tests.append(OrderedTest(name=t.name, evidence=pii.mask(t.evidence)))
    instructions: list[Instruction] = []
    for x in visit.lifestyle_and_followup:
        if where(x.evidence) is None:
            unverified.append(UnverifiedItem(kind="instruction", text=pii.mask(x.text),
                                             evidence=pii.mask(x.evidence)))
        else:
            instructions.append(Instruction(text=pii.mask(x.text), evidence=pii.mask(x.evidence)))
    single: dict[str, str | None] = {}
    for kind in ("chief_complaint", "preliminary_assessment"):
        item = getattr(visit, kind)
        if item is None:
            single[kind] = None
        elif where(item.evidence) is None:
            unverified.append(UnverifiedItem(kind=kind, text=pii.mask(item.text),  # type: ignore[arg-type]
                                             evidence=pii.mask(item.evidence)))
            single[kind] = None
        else:
            single[kind] = pii.mask(item.text)
    if unverified:
        flag("unsupported_items_removed")
    if not diarized:
        flag("speakers_not_separated")

    fact_names = [norm(x) for x in [m.name for m in meds] + [t.name for t in tests]]
    terms: list[Term] = []
    dropped = 0
    for term in visit.simplified_terms:
        nt = norm(term.term)
        if find(term.term, texts) is not None or any(nt and (nt in f or f in nt) for f in fact_names if f):
            terms.append(Term(term=term.term, simple_explanation=pii.mask(term.simple_explanation)))
        else:
            dropped += 1
    if dropped:
        warnings.append(f"{dropped} explained term(s) were not said in the visit and were left out.")
    if not (meds or tests or instructions or single["chief_complaint"] or single["preliminary_assessment"]):
        warnings.append("No complaint, assessment, medicine, test or instruction was found in the recording.")

    seg_out = [Segment(speaker=x.speaker, role=roles.get(x.speaker, "unknown") if diarized else "unknown",
                       start=x.start, end=x.end, text=x.text) for x in segs]
    raw = "\n".join(f"{x.speaker} ({x.role}): {x.text}" for x in seg_out)
    return ConsultationResponse(
        request_id=request_id, consultation_id=opts.consultation_id, language=spoken,
        visit_title=pii.mask(visit.visit_title) if visit.visit_title else None,
        chief_complaint=single["chief_complaint"], preliminary_assessment=single["preliminary_assessment"],
        medications=meds, ordered_tests=tests, lifestyle_and_followup=instructions,
        explanations=Explanations(language=summary_lang, patient_summary=pii.mask(visit.patient_summary),  # type: ignore[arg-type]
                                  simplified_terms=terms, notice=NOTICE[summary_lang]),
        transcript=Transcript(segments=seg_out, raw_transcript=raw) if opts.include_transcript else None,
        unverified_items=unverified, needs_review=bool(reasons), review_reasons=reasons, warnings=warnings,
        processing=Processing(approach="B", stt_provider=None, stt_model=None, llm_provider="", llm_model=None,
                              audio_seconds=None, stt_ms=None, llm_ms=0, total_ms=0, input_tokens=0,
                              output_tokens=0, mock=False))
