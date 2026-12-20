"""What the model is asked for and what it must return."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from assistant.errors import ProviderFailed


class _LLM(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Sentence(_LLM):
    text: str = Field(description="One short sentence, no citation marks.")
    fact_ids: list[str] = Field(description="The ids of the facts this sentence uses, e.g. ['F3', 'F7'].")


class ResultRef(_LLM):
    fact_id: str = Field(description="The id of one test_result fact the answer mentions, e.g. 'F4'.")
    test: str = Field(description="The test name, copied from that fact.")
    value: str = Field(description="The value, copied exactly from that fact.")
    unit: str | None = Field(description="The unit, copied exactly from that fact (null if it has none).")


class Answer(_LLM):
    answer_type: Literal["from_record", "not_in_record", "refused"]
    sentences: list[Sentence] = Field(description="Empty unless answer_type is from_record.")
    results: list[ResultRef] = Field(default_factory=list, description=(
        "Every test_result fact the sentences mention, one item each. Empty when none is mentioned."))


def answer_schema() -> dict:
    """The JSON schema sent to the model. `results` is required there (strict structured outputs need every
    field listed), but an answer without it still parses, as an empty list."""
    schema = Answer.model_json_schema()
    schema["properties"]["results"].pop("default", None)
    schema["required"] = [*schema.get("required", []), "results"]
    return schema


def parse_answer(text: str) -> Answer:
    try:
        return Answer.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError) as e:
        raise ProviderFailed("invalid_output") from e


@dataclass
class Ask:
    """Everything the model sees. The question and history are already masked."""
    language: str
    question: str
    history: list[dict]
    facts: list[dict]  # each {"id": "F1", ...fact fields}
    task: Literal["chat", "summary"] = "chat"  # summary: question and history are empty


@dataclass
class AnswerResult:
    answer: Answer
    model: str | None
    input_tokens: int = 0
    output_tokens: int = 0
    notes: list[str] = field(default_factory=list)


class Answerer(ABC):
    name: str = "base"
    model: str | None = None

    @abstractmethod
    def answer(self, ask: Ask) -> AnswerResult:
        """Raises ProviderFailed on any failure (timeout, HTTP error, refusal, invalid JSON twice)."""
