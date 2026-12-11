"""Speech-to-text, text-model and audio-model connectors (S2, S3). Plain HTTPS calls (httpx) except Anthropic,
which uses its SDK. Keys come from the environment only. Audio and text are never logged."""

from __future__ import annotations

import base64
import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
from pydantic import ValidationError

from scribe.audio import Audio
from scribe.config import Settings
from scribe.errors import ServiceError
from scribe.prompt import (
    AUDIO_EXTRA,
    RULES,
    audio_message,
    audio_schema,
    text_message,
    visit_schema,
)
from scribe.schemas import LLMAudioVisit, LLMVisit


@dataclass
class Seg:
    speaker: str
    text: str
    start: float | None = None
    end: float | None = None


@dataclass
class STTResult:
    segments: list[Seg]
    diarized: bool
    model: str
    duration: float | None = None
    language: str | None = None


@dataclass
class Usage:
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    ms: int = 0


@dataclass
class LLMResult:
    visit: LLMVisit
    usage: Usage


@dataclass
class AudioResult:
    parsed: LLMAudioVisit
    usage: Usage


@dataclass
class Http:
    """Injectable transport so tests never reach the network."""
    transport: httpx.BaseTransport | None = None
    calls: list[str] = field(default_factory=list)

    def client(self, settings: Settings) -> httpx.Client:
        return httpx.Client(timeout=httpx.Timeout(settings.provider_timeout_seconds), transport=self.transport,
                            follow_redirects=False)


def _secret(s: Any) -> str:
    return s.get_secret_value() if s else ""


def _post(http: Http, settings: Settings, url: str, **kw: Any) -> dict:
    """POST with retries on 429 / 5xx / network errors. Raises ServiceError; never echoes bodies."""
    last: Exception | None = None
    for attempt in range(settings.provider_max_retries + 1):
        try:
            with http.client(settings) as c:
                r = c.post(url, **kw)
        except httpx.TimeoutException as e:
            last = ServiceError("provider_timeout", "The AI provider timed out.")
            last.__cause__ = e
        except httpx.HTTPError as e:
            last = ServiceError("provider_error", "Could not reach the AI provider.")
            last.__cause__ = e
        else:
            if r.status_code == 200:
                try:
                    return r.json()
                except ValueError as e:
                    raise ServiceError("provider_error", "The AI provider sent an unreadable answer.") from e
            if r.status_code not in (408, 409, 429) and r.status_code < 500:
                raise ServiceError("provider_error", f"AI provider error (HTTP {r.status_code}).")
            last = ServiceError("provider_error", f"AI provider error (HTTP {r.status_code}).")
        if attempt < settings.provider_max_retries:
            time.sleep(min(2 ** attempt, 8) * 0.5)
    raise last  # type: ignore[misc]


# ================================================================ speech-to-text (approach B)

def _language_param(hint: str, style: str) -> str | None:
    if hint == "auto":
        return None
    return {"iso1": hint, "iso3": {"ar": "ara", "en": "eng"}[hint]}[style]


class OpenAISTT:
    """OpenAI /audio/transcriptions. Diarizing models return speaker segments; Whisper-style models (also on
    OpenAI-compatible hosts such as Groq) return segments without speakers."""
    name = "openai"

    def __init__(self, settings: Settings, http: Http, *, base_url: str, key: str, model: str) -> None:
        self.s, self.http, self.base, self.key, self.model = settings, http, base_url.rstrip("/"), key, model
        self.diarize = "diarize" in model

    def transcribe(self, audio: Audio, language_hint: str) -> STTResult:
        data: dict[str, str] = {"model": self.model}
        if self.diarize:
            data |= {"response_format": "diarized_json", "chunking_strategy": "auto"}
        elif "whisper" in self.model:
            data["response_format"] = "verbose_json"
        else:
            data["response_format"] = "json"
        if (lang := _language_param(language_hint, "iso1")) is not None:
            data["language"] = lang
        body = _post(self.http, self.s, f"{self.base}/audio/transcriptions",
                     headers={"Authorization": f"Bearer {self.key}"},
                     data=data, files={"file": (audio.filename, audio.data, audio.mime)})
        segs = [Seg(str(x.get("speaker") or "S?"), str(x.get("text") or "").strip(), x.get("start"), x.get("end"))
                for x in body.get("segments") or [] if str(x.get("text") or "").strip()]
        if not segs and (body.get("text") or "").strip():
            segs = [Seg("S?", body["text"].strip())]
        diarized = self.diarize and any(x.get("speaker") for x in body.get("segments") or [])
        if not diarized:
            for sg in segs:
                sg.speaker = "S?"
        dur = body.get("duration") or (body.get("usage") or {}).get("seconds")
        return STTResult(segs, diarized, self.model, float(dur) if dur else None, body.get("language"))


class ElevenLabsSTT:
    """ElevenLabs Speech to Text (Scribe) with diarization; words are grouped into speaker turns."""
    name = "elevenlabs"
    URL = "https://api.elevenlabs.io/v1/speech-to-text"

    def __init__(self, settings: Settings, http: Http, *, key: str, model: str) -> None:
        self.s, self.http, self.key, self.model = settings, http, key, model

    def transcribe(self, audio: Audio, language_hint: str) -> STTResult:
        data = {"model_id": self.model, "diarize": "true", "tag_audio_events": "false",
                "timestamps_granularity": "word"}
        if (lang := _language_param(language_hint, "iso3")) is not None:
            data["language_code"] = lang
        params = {"enable_logging": "false"} if self.s.elevenlabs_zero_retention else {}
        body = _post(self.http, self.s, self.URL, headers={"xi-api-key": self.key}, params=params,
                     data=data, files={"file": (audio.filename, audio.data, audio.mime)})
        segs: list[Seg] = []
        for w in body.get("words") or []:
            if w.get("type") not in (None, "word", "spacing"):
                continue
            spk = str(w.get("speaker_id") or "S?")
            if segs and segs[-1].speaker == spk:
                segs[-1].text += w.get("text") or ""
                segs[-1].end = w.get("end", segs[-1].end)
            elif w.get("type") != "spacing":
                segs.append(Seg(spk, w.get("text") or "", w.get("start"), w.get("end")))
        for sg in segs:
            sg.text = sg.text.strip()
        segs = [sg for sg in segs if sg.text]
        if not segs and (body.get("text") or "").strip():
            segs = [Seg("S?", body["text"].strip())]
        dur = max((w.get("end") or 0 for w in body.get("words") or []), default=0) or None
        return STTResult(segs, any(sg.speaker != "S?" for sg in segs), self.model, dur, body.get("language_code"))


# ================================================================ text model (approach B)

def _visit(raw: str | dict) -> LLMVisit:
    return LLMVisit.model_validate(json.loads(raw) if isinstance(raw, str) else raw)


class OpenAICompatLLM:
    """Chat Completions with a strict JSON schema: OpenAI, OpenRouter, DeepSeek, Gemini's OpenAI endpoint..."""
    name = "openai_compatible"

    def __init__(self, settings: Settings, http: Http, *, base_url: str, key: str, model: str) -> None:
        self.s, self.http, self.base, self.key, self.model = settings, http, base_url.rstrip("/"), key, model

    def structure(self, transcript: str, summary_language: str, diarized: bool) -> LLMResult:
        t0 = time.perf_counter()
        usage = Usage(self.model)
        body = {"model": self.model, "max_completion_tokens": self.s.max_output_tokens,
                "response_format": {"type": "json_schema",
                                    "json_schema": {"name": "visit", "strict": True, "schema": visit_schema()}},
                "messages": [{"role": "system", "content": RULES},
                             {"role": "user", "content": text_message(transcript, summary_language, diarized)}]}
        for attempt in (1, 2):
            resp = _post(self.http, self.s, f"{self.base}/chat/completions",
                         headers={"Authorization": f"Bearer {self.key}"}, json=body)
            u = resp.get("usage") or {}
            usage.input_tokens += u.get("prompt_tokens") or 0
            usage.output_tokens += u.get("completion_tokens") or 0
            usage.model = resp.get("model") or self.model
            choice = (resp.get("choices") or [{}])[0]
            msg = choice.get("message") or {}
            if msg.get("refusal"):
                raise ServiceError("provider_error", "The model declined to process this visit.")
            try:
                if choice.get("finish_reason") == "length":
                    raise ValueError("truncated")
                visit = _visit(msg.get("content") or "")
                usage.ms = round((time.perf_counter() - t0) * 1000)
                return LLMResult(visit, usage)
            except (ValueError, ValidationError) as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
        raise AssertionError("unreachable")


class AnthropicLLM:
    """Claude through the Anthropic SDK with structured output (same call shape as Layer 0)."""
    name = "anthropic"

    def __init__(self, settings: Settings, *, model: str, client: Any = None) -> None:
        self.s, self.model = settings, model
        if client is None:
            import anthropic
            client = anthropic.Anthropic(api_key=_secret(settings.anthropic_api_key),
                                         timeout=settings.provider_timeout_seconds,
                                         max_retries=settings.provider_max_retries)
        self.client = client

    def structure(self, transcript: str, summary_language: str, diarized: bool) -> LLMResult:
        import anthropic

        t0 = time.perf_counter()
        usage = Usage(self.model)
        params = {"model": self.model, "max_tokens": self.s.max_output_tokens, "system": RULES,
                  "messages": [{"role": "user", "content": text_message(transcript, summary_language, diarized)}],
                  "output_config": {"format": {"type": "json_schema", "schema": visit_schema()}}}
        for attempt in (1, 2):
            try:
                with self.client.messages.stream(**params) as s:
                    msg = s.get_final_message()
            except anthropic.APITimeoutError as e:
                raise ServiceError("provider_timeout", "The AI provider timed out.") from e
            except anthropic.APIConnectionError as e:
                raise ServiceError("provider_error", "Could not reach the AI provider.") from e
            except anthropic.APIStatusError as e:
                raise ServiceError("provider_error", f"AI provider error (HTTP {e.status_code}).") from e
            usage.model = getattr(msg, "model", self.model) or self.model
            usage.input_tokens += msg.usage.input_tokens or 0
            usage.output_tokens += msg.usage.output_tokens or 0
            if msg.stop_reason == "refusal":
                raise ServiceError("provider_error", "The model declined to process this visit.")
            try:
                if msg.stop_reason == "max_tokens":
                    raise ValueError("truncated")
                visit = _visit("".join(b.text for b in msg.content if getattr(b, "type", "") == "text"))
                usage.ms = round((time.perf_counter() - t0) * 1000)
                return LLMResult(visit, usage)
            except (ValueError, ValidationError) as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
        raise AssertionError("unreachable")


# ================================================================ audio model (approach A)

class GeminiAudio:
    """One generateContent call with the audio INLINE (never the File API, which keeps files for 48 hours)."""
    name = "gemini"
    BASE = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, settings: Settings, http: Http, *, key: str, model: str) -> None:
        self.s, self.http, self.key, self.model = settings, http, key, model

    def process(self, audio: Audio, summary_language: str, language_hint: str) -> AudioResult:
        t0 = time.perf_counter()
        usage = Usage(self.model)
        body = {"systemInstruction": {"parts": [{"text": RULES + AUDIO_EXTRA}]},
                "contents": [{"role": "user", "parts": [
                    {"inlineData": {"mimeType": audio.mime, "data": base64.b64encode(audio.data).decode()}},
                    {"text": audio_message(summary_language, language_hint)}]}],
                "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": audio_schema(),
                                     "maxOutputTokens": self.s.max_output_tokens, "temperature": 0}}
        for attempt in (1, 2):
            resp = _post(self.http, self.s, f"{self.BASE}/{self.model}:generateContent",
                         headers={"x-goog-api-key": self.key}, json=body)
            meta = resp.get("usageMetadata") or {}
            usage.input_tokens += meta.get("promptTokenCount") or 0
            usage.output_tokens += (meta.get("candidatesTokenCount") or 0) + (meta.get("thoughtsTokenCount") or 0)
            usage.model = resp.get("modelVersion") or self.model
            cand = (resp.get("candidates") or [{}])[0]
            if cand.get("finishReason") in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST", "SPII"):
                raise ServiceError("provider_error", "The model declined to process this visit.")
            try:
                if cand.get("finishReason") == "MAX_TOKENS":
                    raise ValueError("truncated")
                text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts") or [])
                parsed = LLMAudioVisit.model_validate(json.loads(text))
                usage.ms = round((time.perf_counter() - t0) * 1000)
                return AudioResult(parsed, usage)
            except (ValueError, ValidationError) as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
        raise AssertionError("unreachable")
