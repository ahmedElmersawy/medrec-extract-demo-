"""Gemini adapter (google-genai): JSON output constrained by response_json_schema. Real patient data: a paid key only;
the free tier may use prompts for training (made-up data only)."""

from __future__ import annotations

from typing import Any

from assistant.config import Settings
from assistant.errors import ProviderFailed
from assistant.llm.base import Answerer, AnswerResult, Ask, answer_schema, parse_answer
from assistant.llm.prompt import prompt_for


class GeminiAnswerer(Answerer):
    name = "gemini"

    def __init__(self, settings: Settings, key: str, model: str, client: Any = None) -> None:
        from google import genai  # optional dependency
        from google.genai import types

        self.types = types
        self.settings = settings
        self.model = model
        self.client = client or genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=int(settings.llm_timeout_seconds * 1000)))

    def answer(self, ask: Ask) -> AnswerResult:
        system, user = prompt_for(ask)
        cfg = self.types.GenerateContentConfig(
            system_instruction=system, response_mime_type="application/json",
            response_json_schema=answer_schema(), max_output_tokens=self.settings.llm_max_output_tokens)
        tin = tout = 0
        for attempt in (1, 2):
            try:
                resp = self.client.models.generate_content(model=self.model, contents=[user],
                                                           config=cfg)
            except Exception as e:
                raise ProviderFailed("provider_error") from e
            um = getattr(resp, "usage_metadata", None)
            tin += getattr(um, "prompt_token_count", 0) or 0
            tout += getattr(um, "candidates_token_count", 0) or 0
            try:
                ans = parse_answer(resp.text or "")
                return AnswerResult(ans, self.model, tin, tout, ["validation_retry"] if attempt == 2 else [])
            except ProviderFailed:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")
