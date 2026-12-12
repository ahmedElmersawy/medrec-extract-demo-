"""Gemini adapter (google-genai): JSON output constrained by response_json_schema. Use a paid key only:
the free tier may use prompts for training."""

from __future__ import annotations

from typing import Any

from translator.config import Settings
from translator.errors import ProviderFailed
from translator.llm.base import AskItem, ExplainResult, Explainer, answer_schema, parse_answer
from translator.llm.prompt import SYSTEM_PROMPT, user_message


class GeminiExplainer(Explainer):
    name = "gemini"

    def __init__(self, settings: Settings, key: str, model: str, client: Any = None) -> None:
        from google import genai  # optional dependency
        from google.genai import types

        self.types = types
        self.settings = settings
        self.model = model
        self.client = client or genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=int(settings.llm_timeout_seconds * 1000)))

    def explain(self, items: list[AskItem], language: str) -> ExplainResult:
        cfg = self.types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT, response_mime_type="application/json",
            response_json_schema=answer_schema(), max_output_tokens=self.settings.llm_max_output_tokens)
        tin = tout = 0
        for attempt in (1, 2):
            try:
                resp = self.client.models.generate_content(model=self.model, contents=[user_message(items, language)],
                                                           config=cfg)
            except Exception as e:  # noqa: BLE001 - the SDK raises several unrelated types
                raise ProviderFailed("provider_error") from e
            um = getattr(resp, "usage_metadata", None)
            tin += getattr(um, "prompt_token_count", 0) or 0
            tout += getattr(um, "candidates_token_count", 0) or 0
            try:
                ans = parse_answer(resp.text or "")
                return ExplainResult(ans, self.model, tin, tout, ["validation_retry"] if attempt == 2 else [])
            except ProviderFailed:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")
