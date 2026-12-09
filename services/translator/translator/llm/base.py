"""What the model is asked for and what it must return."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from translator.errors import ProviderFailed


class _LLM(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AskItem(_LLM):
    item_id: str
    kind: Literal["lab_test", "medicine"]
    name: str
    unit: str | None = None
    position: Literal["below_range", "within_range", "above_range", "not_compared"] | None = None


class AnswerItem(_LLM):
    item_id: str
    about: str | None = Field(description="Lab test: what it measures. Medicine: what this kind of medicine is "
                                          "generally used for. Null if you do not recognise the name.")
    general_context: str | None = Field(description="Only for lab tests with position above_range or below_range: "
                                                    "general context, no diagnosis. Otherwise null.")


class Answer(_LLM):
    items: list[AnswerItem]


def answer_schema() -> dict:
    return Answer.model_json_schema()


def parse_answer(text: str) -> Answer:
    try:
        return Answer.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ProviderFailed("invalid_output") from e


@dataclass
class ExplainResult:
    answer: Answer
    model: str | None
    input_tokens: int = 0
    output_tokens: int = 0
    notes: list[str] = field(default_factory=list)


class Explainer(ABC):
    name: str = "base"
    model: str | None = None

    @abstractmethod
    def explain(self, items: list[AskItem], language: str) -> ExplainResult:
        """Raises ProviderFailed on any failure (timeout, HTTP error, refusal, invalid JSON twice)."""
