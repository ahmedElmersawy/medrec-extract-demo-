"""Provider selection. With no key for the chosen provider the service falls back to `mock`
(D38): it starts and serves, but every response is marked for review."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from app.config import DEFAULT_MODELS, Settings
from app.services.llm.base import LLMProvider

log = logging.getLogger("ingestion")


@dataclass(frozen=True)
class ProviderChoice:
    name: str  # provider actually used
    requested: str
    fell_back_to_mock: bool
    text_model: str | None
    vision_model: str | None


def resolve_provider(settings: Settings) -> ProviderChoice:
    req = settings.llm_provider
    if req != "mock" and settings.provider_key(req) is None:
        return ProviderChoice("mock", req, True, "mock", "mock")
    default_text, default_vision = DEFAULT_MODELS[req]
    text = settings.text_model or default_text
    vision = settings.vision_model or default_vision
    if req == "mock":
        text, vision = "mock", "mock"
    if text is None or vision is None:
        raise ValueError(f"LLM_PROVIDER={req} needs TEXT_MODEL and VISION_MODEL set explicitly.")
    return ProviderChoice(req, req, False, text, vision)


def build_provider(settings: Settings) -> tuple[LLMProvider, ProviderChoice]:
    primary, choice = _build_one(settings)
    fb = settings.fallback_provider
    if choice.name == "mock" or not fb:
        return primary, choice
    sub = settings.model_copy(update={"llm_provider": fb, "text_model": settings.fallback_text_model,
                                      "vision_model": settings.fallback_vision_model,
                                      "fallback_provider": None})
    if resolve_provider(sub).fell_back_to_mock:
        log.warning("event=backup_model_disabled reason=no_api_key provider=%s", fb)
        return primary, choice
    from app.services.llm.fallback import FallbackProvider

    backup, _ = _build_one(sub)
    return FallbackProvider(primary, backup), choice


def _build_one(settings: Settings) -> tuple[LLMProvider, ProviderChoice]:
    choice = resolve_provider(settings)
    if choice.fell_back_to_mock:
        log.warning("event=provider_fallback requested=%s used=mock reason=no_api_key "
                    "(every response will be marked needs_review: mock_provider)", choice.requested)
    if choice.name == "mock":
        from app.services.llm.mock_provider import MockProvider

        return MockProvider(settings.mock_fixtures_dir), choice
    if choice.name == "anthropic":
        from app.services.llm.anthropic_provider import AnthropicProvider

        return AnthropicProvider(settings, choice.text_model, choice.vision_model), choice
    if choice.name == "gemini":
        from app.services.llm.gemini_provider import GeminiProvider

        return GeminiProvider(settings, choice.text_model, choice.vision_model), choice
    if choice.name == "openrouter":
        from app.services.llm.openrouter_provider import OpenRouterProvider

        return OpenRouterProvider(settings, choice.text_model, choice.vision_model), choice
    from app.services.llm.openai_provider import OpenAIProvider

    return OpenAIProvider(settings, choice.text_model, choice.vision_model), choice
