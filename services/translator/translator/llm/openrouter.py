"""OpenRouter adapter (OpenAI-compatible Chat Completions, strict json_schema). Routes only to hosts that
honour structured output and that do not keep or train on prompts (data_collection: deny)."""

from __future__ import annotations

from typing import Any

from translator.config import Settings
from translator.errors import ProviderFailed
from translator.llm.base import AskItem, ExplainResult, Explainer, answer_schema, parse_answer
from translator.llm.prompt import SYSTEM_PROMPT, user_message

EXTRA_BODY = {"provider": {"require_parameters": True, "data_collection": "deny"}, "usage": {"include": True}}


class OpenRouterExplainer(Explainer):
    name = "openrouter"

    def __init__(self, settings: Settings, key: str, model: str, client: Any = None) -> None:
        import openai  # optional dependency

        self.openai = openai
        self.settings = settings
        self.model = model
        self.client = client or openai.OpenAI(api_key=key, base_url=settings.openrouter_base_url,
                                              timeout=settings.llm_timeout_seconds,
                                              max_retries=settings.llm_max_retries)

    def explain(self, items: list[AskItem], language: str) -> ExplainResult:
        fmt = {"type": "json_schema", "json_schema": {"name": "explanations", "strict": True,
                                                      "schema": answer_schema()}}
        tin = tout = 0
        for attempt in (1, 2):
            try:
                resp = self.client.chat.completions.create(
                    model=self.model, response_format=fmt, max_completion_tokens=self.settings.llm_max_output_tokens,
                    messages=[{"role": "system", "content": SYSTEM_PROMPT},
                              {"role": "user", "content": user_message(items, language)}],
                    extra_body=EXTRA_BODY)
            except self.openai.APITimeoutError as e:
                raise ProviderFailed("provider_timeout") from e
            except self.openai.OpenAIError as e:
                raise ProviderFailed("provider_error") from e
            if resp.usage:
                tin += resp.usage.prompt_tokens or 0
                tout += resp.usage.completion_tokens or 0
            choice = resp.choices[0]
            if getattr(choice.message, "refusal", None):
                raise ProviderFailed("refusal")
            try:
                ans = parse_answer(choice.message.content or "")
                return ExplainResult(ans, getattr(resp, "model", self.model), tin, tout,
                                     ["validation_retry"] if attempt == 2 else [])
            except ProviderFailed:
                if attempt == 2:
                    raise
        raise AssertionError("unreachable")
