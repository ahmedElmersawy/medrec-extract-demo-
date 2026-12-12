"""Backup model across providers: when the main model fails or times out, the same pages go to a second model.

Only provider failures switch (provider_error, provider_timeout: overload, outage, network, output that failed
validation twice). The answer records which model it came from: `usage.model` is the backup model and
`usage.model_requested` the main one, so cost is computed for the model that answered and the response gets the
warning `backup_model_used`. Nothing of the document is logged, only the error code and the providers.
"""

from __future__ import annotations

from collections.abc import Callable

from app import logs
from app.errors import ServiceError
from app.services.llm.base import CallContext, ImageInput, LLMCallResult, LLMProvider, TextInput

SWITCH_ON = frozenset({"provider_error", "provider_timeout"})


class FallbackProvider(LLMProvider):
    def __init__(self, primary: LLMProvider, backup: LLMProvider) -> None:
        self.primary, self.backup = primary, backup
        self.name, self.text_model, self.vision_model = primary.name, primary.text_model, primary.vision_model

    def _call(self, first: Callable[[], LLMCallResult], second: Callable[[], LLMCallResult], requested: str,
              ctx: CallContext) -> LLMCallResult:
        try:
            return first()
        except ServiceError as e:
            if e.error_code not in SWITCH_ON:
                raise
            logs.event("backup_model_used", request_id=ctx.request_id, error_code=e.error_code,
                       provider=f"{self.primary.name}->{self.backup.name}")
        res = second()  # if the backup fails too, its error is the answer (fail closed)
        res.usage.model_requested = requested
        res.used_backup = True
        return res

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        return self._call(lambda: self.primary.extract_from_text(inp, ctx),
                          lambda: self.backup.extract_from_text(inp, ctx), self.primary.text_model, ctx)

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        return self._call(lambda: self.primary.extract_from_images(inp, ctx),
                          lambda: self.backup.extract_from_images(inp, ctx), self.primary.vision_model, ctx)
