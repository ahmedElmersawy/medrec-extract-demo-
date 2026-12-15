"""Model adapters. Each returns the parsed answer or raises ProviderFailed. They see the record as numbered facts
and the masked question; the answer is checked by code (assistant/safety.py) before anyone reads it."""

from __future__ import annotations

from assistant.config import Settings
from assistant.llm.base import Answerer
from assistant.llm.mock import MockAnswerer


def build_answerer(settings: Settings) -> tuple[Answerer, bool]:
    """Returns (answerer, fell_back_to_mock). A missing key falls back to the mock and /health says so."""
    p = settings.llm_provider
    if p == "mock":
        return MockAnswerer(), False
    key = settings.key_for(p)
    if not key:
        return MockAnswerer(), True
    model = settings.model_for(p)
    if not model:
        raise ValueError(f"LLM_MODEL must be set for provider {p}")
    if p == "anthropic":
        from assistant.llm.anthropic import AnthropicAnswerer
        return AnthropicAnswerer(settings, key, model), False
    if p == "openrouter":
        from assistant.llm.openrouter import OpenRouterAnswerer
        return OpenRouterAnswerer(settings, key, model), False
    if p == "gemini":
        from assistant.llm.gemini import GeminiAnswerer
        return GeminiAnswerer(settings, key, model), False
    raise ValueError(f"unknown provider {p}")
