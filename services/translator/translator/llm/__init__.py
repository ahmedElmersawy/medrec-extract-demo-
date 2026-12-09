"""Model adapters. Each returns the parsed AI answer or raises ProviderFailed; none of them see values,
ranges, doses, dates, names of people or organisations: only test names, units and medicine names."""

from __future__ import annotations

from translator.config import Settings
from translator.llm.base import Explainer
from translator.llm.mock import MockExplainer


def build_explainer(settings: Settings) -> tuple[Explainer, bool]:
    """Returns (explainer, fell_back_to_mock). A missing key falls back to the mock and /health says so."""
    p = settings.llm_provider
    if p == "mock":
        return MockExplainer(), False
    key = settings.key_for(p)
    if not key:
        return MockExplainer(), True
    model = settings.model_for(p)
    if not model:
        raise ValueError(f"LLM_MODEL must be set for provider {p}")
    if p == "anthropic":
        from translator.llm.anthropic import AnthropicExplainer
        return AnthropicExplainer(settings, key, model), False
    if p == "openrouter":
        from translator.llm.openrouter import OpenRouterExplainer
        return OpenRouterExplainer(settings, key, model), False
    if p == "gemini":
        from translator.llm.gemini import GeminiExplainer
        return GeminiExplainer(settings, key, model), False
    raise ValueError(f"unknown provider {p}")
