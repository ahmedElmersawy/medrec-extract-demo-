"""Anthropic adapter: native structured outputs (output_config.format json_schema), streaming, SDK retries
with backoff on 429/5xx, one validation retry, optional server-side fallbacks for Sonnet/Opus 5.5 (D53)."""

from __future__ import annotations

import base64
import json
import time
from typing import Any

import anthropic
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

FALLBACK_BETA = "server-side-fallback-2026-07-01"
FALLBACK_MODELS = ("claude-sonnet-5-5", "claude-opus-5-5")


class InvalidOutput(Exception):
    pass


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, settings: Settings, text_model: str, vision_model: str, client: Any = None) -> None:
        self.settings = settings
        self.text_model = text_model
        self.vision_model = vision_model
        key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else None
        self.client = client or anthropic.Anthropic(api_key=key, timeout=settings.llm_timeout_seconds,
                                                    max_retries=settings.llm_max_retries)

    # ------------------------------------------------------------------ request
    def _params(self, model: str, content: list[dict], effort: str, profile: str = "v1.1") -> dict[str, Any]:
        return {
            "model": model,
            "max_tokens": self.settings.llm_max_output_tokens,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": content}],
            "output_config": {"format": {"type": "json_schema", "schema": extraction_schema(profile)}, "effort": effort},
        }

    def _send(self, params: dict[str, Any]) -> tuple[Any, float | None]:
        """Returns (final message, time to first streamed event in ms)."""
        use_fallbacks = self.settings.llm_server_fallbacks and params["model"] in FALLBACK_MODELS
        try:
            stream = (self.client.beta.messages.stream(**params, betas=[FALLBACK_BETA], fallbacks="default")
                      if use_fallbacks else self.client.messages.stream(**params))
            t0 = time.perf_counter()
            first: float | None = None
            with stream as s:
                for _event in s:
                    if first is None:
                        first = (time.perf_counter() - t0) * 1000
                return s.get_final_message(), first
        except anthropic.APITimeoutError as e:
            raise ServiceError("provider_timeout", "The model provider timed out.") from e
        except anthropic.APIConnectionError as e:
            raise ServiceError("provider_error", "Could not reach the model provider.") from e
        except anthropic.APIStatusError as e:
            raise ServiceError("provider_error", f"Model provider error (HTTP {e.status_code}).") from e

    @staticmethod
    def _parse(msg: Any, profile: str = "v1.1"):  # noqa: ANN205
        if msg.stop_reason == "refusal":
            raise ServiceError("provider_error", "The model declined to process this document.")
        if msg.stop_reason == "max_tokens":
            raise InvalidOutput("output truncated at max_tokens")
        text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
        try:
            return parse_extraction(json.loads(text), profile)
        except (json.JSONDecodeError, ValidationError) as e:
            raise InvalidOutput(type(e).__name__) from e

    def _call(self, model: str, content: list[dict], effort: str, profile: str = "v1.1") -> LLMCallResult:
        t0 = time.perf_counter()
        params = self._params(model, content, effort, profile)
        usage = Usage(model=model, model_requested=model)
        retried = False
        for attempt in (1, 2):
            msg, ttft = self._send(params)
            usage.ttft_ms = usage.ttft_ms if usage.ttft_ms is not None else ttft
            usage.stop_reason = getattr(msg, "stop_reason", None)
            u = msg.usage
            usage.model = getattr(msg, "model", model) or model  # the model that actually answered (fallbacks)
            usage.input_tokens += u.input_tokens or 0
            usage.output_tokens += u.output_tokens or 0
            usage.cache_read_tokens += getattr(u, "cache_read_input_tokens", 0) or 0
            usage.cache_write_tokens += getattr(u, "cache_creation_input_tokens", 0) or 0
            try:
                ext = self._parse(msg, profile)
                return LLMCallResult(ext, usage, retried, (time.perf_counter() - t0) * 1000)
            except InvalidOutput as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
                retried = True
                usage.retries += 1
        raise AssertionError("unreachable")

    # ------------------------------------------------------------------ API
    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        content = [{"type": "text", "text": text_user_message(inp)}]
        return self._call(self.text_model, content, self.settings.text_effort, ctx.profile)

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        content: list[dict] = []
        for page, data, media_type in inp.pages:
            content.append({"type": "text", "text": f"Page {page}:"})
            content.append({"type": "image", "source": {"type": "base64", "media_type": media_type,
                                                         "data": base64.standard_b64encode(data).decode()}})
        content.append({"type": "text", "text": image_instruction(inp, ctx.include_raw_text)})
        return self._call(self.vision_model, content, self.settings.vision_effort, ctx.profile)
