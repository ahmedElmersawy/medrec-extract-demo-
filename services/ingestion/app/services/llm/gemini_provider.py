"""Gemini adapter (optional; `uv sync --extra service-gemini`). Same prompt and strict JSON schema as the
Claude adapter, sent as `response_json_schema`; Pydantic re-validates; one validation retry.
Free-tier keys: synthetic test documents only (Google may use free-tier content to improve its products)."""

from __future__ import annotations

import json
import time
from typing import Any

from pydantic import ValidationError

from app.config import Settings
from app.errors import ServiceError
from app.services.llm.base import (
    CallContext,
    ImageInput,
    LLMCallResult,
    parse_extraction,
    LLMProvider,
    TextInput,
    Usage,
)
from app.services.llm.prompt import SYSTEM_PROMPT, extraction_schema, image_instruction, text_user_message


class GeminiProvider(LLMProvider):
    name = "gemini"
    backoff_seconds = 2.0

    def __init__(self, settings: Settings, text_model: str, vision_model: str, client: Any = None) -> None:
        self.settings = settings
        self.text_model = text_model
        self.vision_model = vision_model
        try:
            from google.genai import types
        except ImportError as e:  # fail at startup, not on the first request
            raise RuntimeError("LLM_PROVIDER=gemini needs `uv sync --extra service-gemini`") from e
        self.types = types
        if client is None:
            from google import genai

            key = settings.gemini_api_key.get_secret_value() if settings.gemini_api_key else None
            client = genai.Client(api_key=key, http_options=types.HttpOptions(
                timeout=int(settings.llm_timeout_seconds * 1000)))
        self.client = client

    def _config(self, profile: str = "v1.1") -> Any:
        return self.types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT, response_mime_type="application/json",
            response_json_schema=extraction_schema(profile), max_output_tokens=self.settings.llm_max_output_tokens)

    def _generate(self, model: str, contents: list, profile: str = "v1.1") -> Any:
        """One request, retried with exponential backoff on rate limits and temporary server errors
        (429/500/502/503/504), like the Anthropic SDK does; other errors fail at once."""
        for attempt in range(self.settings.llm_max_retries + 1):
            try:
                self._transient_retries = attempt
                return self.client.models.generate_content(model=model, contents=contents,
                                                           config=self._config(profile))
            except Exception as e:  # map by class name/code: no hard dependency on the SDK's error module
                name = type(e).__name__
                status = getattr(e, "code", None)
                transient = status in (429, 500, 502, 503, 504) or "Timeout" in name
                if transient and attempt < self.settings.llm_max_retries:
                    time.sleep(self.backoff_seconds * (2 ** attempt))
                    continue
                code = "provider_timeout" if "Timeout" in name or "Deadline" in name else "provider_error"
                raise ServiceError(code, f"Model provider error{f' (HTTP {status})' if status else ''}.") from e
        raise AssertionError("unreachable")

    def _call(self, model: str, contents: list, profile: str = "v1.1") -> LLMCallResult:
        t0 = time.perf_counter()
        usage = Usage(model=model, model_requested=model, thinking_tokens=0)
        retried = False
        for attempt in (1, 2):
            resp = self._generate(model, contents, profile)
            usage.retries += getattr(self, "_transient_retries", 0)
            um = getattr(resp, "usage_metadata", None)
            if um is not None:
                usage.input_tokens += um.prompt_token_count or 0
                thoughts = getattr(um, "thoughts_token_count", 0) or 0
                usage.thinking_tokens = (usage.thinking_tokens or 0) + thoughts
                usage.output_tokens += (um.candidates_token_count or 0) + thoughts
                usage.cache_read_tokens += getattr(um, "cached_content_token_count", 0) or 0
            usage.model = getattr(resp, "model_version", None) or model
            cand = (resp.candidates or [None])[0]
            reason = str(getattr(cand, "finish_reason", "") or "")
            usage.stop_reason = reason.rsplit(".", 1)[-1] or None
            if any(x in reason for x in ("SAFETY", "PROHIBITED", "BLOCKLIST", "RECITATION")):
                raise ServiceError("provider_error", "The model declined to process this document.")
            try:
                if "MAX_TOKENS" in reason:
                    raise ValueError("truncated")
                ext = parse_extraction(json.loads(resp.text or ""), profile)
                return LLMCallResult(ext, usage, retried, (time.perf_counter() - t0) * 1000)
            except (ValueError, ValidationError) as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
                retried = True
                usage.retries += 1
        raise AssertionError("unreachable")

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        return self._call(self.text_model, [text_user_message(inp)], ctx.profile)

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        parts: list = []
        for page, data, media_type in inp.pages:
            parts.append(f"Page {page}:")
            parts.append(self.types.Part.from_bytes(data=data, mime_type=media_type))
        parts.append(image_instruction(inp, ctx.include_raw_text))
        return self._call(self.vision_model, parts, ctx.profile)
