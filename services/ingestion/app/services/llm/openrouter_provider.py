"""OpenRouter adapter: one key for Claude, Gemini, OpenAI and others through OpenRouter's OpenAI-compatible API
(https://openrouter.ai/api/v1). Same request as the OpenAI adapter (Chat Completions, strict json_schema), plus:
  - provider.require_parameters: route only to hosts that honour response_format (structured output), and
  - provider.data_collection = "deny": skip hosts that may store or train on the request (medical documents).
Models by OpenRouter id (TEXT_MODEL / VISION_MODEL), e.g. anthropic/claude-sonnet-5-5."""

from __future__ import annotations

from typing import ClassVar

from app.config import Settings
from app.services.llm.openai_provider import OpenAIProvider


class OpenRouterProvider(OpenAIProvider):
    name = "openrouter"
    extra_body: ClassVar[dict] = {"provider": {"require_parameters": True, "data_collection": "deny"}, "usage": {"include": True}}

    def _key(self, settings: Settings) -> str | None:
        return settings.openrouter_api_key.get_secret_value() if settings.openrouter_api_key else None

    def _base_url(self, settings: Settings) -> str | None:
        return settings.openrouter_base_url
