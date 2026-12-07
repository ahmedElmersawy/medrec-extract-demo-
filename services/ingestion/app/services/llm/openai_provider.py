"""OpenAI adapter (optional; `uv sync --extra service-openai`). Chat Completions with a strict json_schema
response_format, SDK retries, one validation retry. Models must be set explicitly (TEXT_MODEL/VISION_MODEL)."""

from __future__ import annotations

import base64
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


class OpenAIProvider(LLMProvider):
    name = "openai"
    extra_body: dict | None = None  # vendor-specific request fields (OpenRouter routing)

    def __init__(self, settings: Settings, text_model: str, vision_model: str, client: Any = None) -> None:
        self.settings = settings
        self.text_model = text_model
        self.vision_model = vision_model
        if client is None:
            try:
                import openai
            except ImportError as e:  # fail at startup, not on the first request
                raise RuntimeError("LLM_PROVIDER=openai needs `uv sync --extra service-openai`") from e
            client = openai.OpenAI(api_key=self._key(settings), base_url=self._base_url(settings),
                                   timeout=settings.llm_timeout_seconds, max_retries=settings.llm_max_retries)
        self.client = client

    def _key(self, settings: Settings) -> str | None:
        return settings.openai_api_key.get_secret_value() if settings.openai_api_key else None

    def _base_url(self, settings: Settings) -> str | None:
        return None  # the SDK default (api.openai.com)

    def _call(self, model: str, content: list[dict], profile: str = "v1.1") -> LLMCallResult:
        t0 = time.perf_counter()
        usage = Usage(model=model, model_requested=model)
        retried = False
        fmt = {"type": "json_schema",
               "json_schema": {"name": "extraction", "strict": True, "schema": extraction_schema(profile)}}
        for attempt in (1, 2):
            try:
                resp = self.client.chat.completions.create(
                    model=model, response_format=fmt, max_completion_tokens=self.settings.llm_max_output_tokens,
                    messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": content}],
                    **({"extra_body": self.extra_body} if self.extra_body else {}))
            except Exception as e:  # openai is optional: map by class name, no hard import
                name = type(e).__name__
                code = "provider_timeout" if "Timeout" in name else "provider_error"
                raise ServiceError(code, "Model provider error.") from e
            usage.model = getattr(resp, "model", model) or model
            if resp.usage:
                usage.input_tokens += resp.usage.prompt_tokens or 0
                usage.output_tokens += resp.usage.completion_tokens or 0
                details = getattr(resp.usage, "completion_tokens_details", None)
                if details is not None and getattr(details, "reasoning_tokens", None) is not None:
                    usage.thinking_tokens = (usage.thinking_tokens or 0) + details.reasoning_tokens
            choice = resp.choices[0]
            usage.stop_reason = getattr(choice, "finish_reason", None)
            if getattr(choice.message, "refusal", None):
                raise ServiceError("provider_error", "The model declined to process this document.")
            try:
                if choice.finish_reason == "length":
                    raise ValueError("truncated")
                ext = parse_extraction(json.loads(choice.message.content or ""), profile)
                return LLMCallResult(ext, usage, retried, (time.perf_counter() - t0) * 1000)
            except (ValueError, ValidationError) as e:
                if attempt == 2:
                    raise ServiceError("provider_error", "Model output failed validation twice.") from e
                retried = True
                usage.retries += 1
        raise AssertionError("unreachable")

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        return self._call(self.text_model, [{"type": "text", "text": text_user_message(inp)}], ctx.profile)

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        content: list[dict] = []
        for page, data, media_type in inp.pages:
            content.append({"type": "text", "text": f"Page {page}:"})
            content.append({"type": "image_url", "image_url": {
                "url": f"data:{media_type};base64,{base64.standard_b64encode(data).decode()}", "detail": "high"}})
        content.append({"type": "text", "text": image_instruction(inp, ctx.include_raw_text)})
        return self._call(self.vision_model, content, ctx.profile)
