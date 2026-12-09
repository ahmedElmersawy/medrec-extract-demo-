"""Claude adapter: structured outputs (output_config.format json_schema), streaming, SDK retries, one
validation retry."""

from __future__ import annotations

from typing import Any

import anthropic

from translator.config import Settings
from translator.errors import ProviderFailed
from translator.llm.base import AskItem, ExplainResult, Explainer, answer_schema, parse_answer
from translator.llm.prompt import SYSTEM_PROMPT, user_message


class AnthropicExplainer(Explainer):
    name = "anthropic"

    def __init__(self, settings: Settings, key: str, model: str, client: Any = None) -> None:
        self.settings = settings
        self.model = model
        self.client = client or anthropic.Anthropic(api_key=key, timeout=settings.llm_timeout_seconds,
                                                    max_retries=settings.llm_max_retries)

    def _send(self, items: list[AskItem], language: str) -> Any:
        params = {
            "model": self.model,
            "max_tokens": self.settings.llm_max_output_tokens,
            "system": SYSTEM_PROMPT,
            "messages": [{"role": "user", "content": user_message(items, language)}],
            "output_config": {"format": {"type": "json_schema", "schema": answer_schema()}},
        }
        try:
            with self.client.messages.stream(**params) as s:
                return s.get_final_message()
        except anthropic.APITimeoutError as e:
            raise ProviderFailed("provider_timeout") from e
        except (anthropic.APIConnectionError, anthropic.APIStatusError) as e:
            raise ProviderFailed("provider_error") from e

    def explain(self, items: list[AskItem], language: str) -> ExplainResult:
        tin = tout = 0
        for attempt in (1, 2):
            msg = self._send(items, language)
            tin += msg.usage.input_tokens or 0
            tout += msg.usage.output_tokens or 0
            if msg.stop_reason == "refusal":
                raise ProviderFailed("refusal")
            text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
            try:
                ans = parse_answer(text)
                return ExplainResult(ans, getattr(msg, "model", self.model) or self.model, tin, tout,
                                     ["validation_retry"] if attempt == 2 else [])
            except ProviderFailed:
                if attempt == 2 or msg.stop_reason == "max_tokens":
                    raise
        raise AssertionError("unreachable")
