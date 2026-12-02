"""Anthropic adapter. Implemented in Feature 0 milestone 4; until then every call fails closed (502)."""

from __future__ import annotations

from app.config import Settings
from app.errors import ServiceError
from app.services.llm.base import CallContext, ImageInput, LLMCallResult, LLMProvider, TextInput


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self, settings: Settings, text_model: str, vision_model: str) -> None:
        self.settings = settings
        self.text_model = text_model
        self.vision_model = vision_model

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        raise ServiceError("provider_error", "Anthropic adapter not implemented yet (milestone 4).")

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        raise ServiceError("provider_error", "Anthropic adapter not implemented yet (milestone 4).")
