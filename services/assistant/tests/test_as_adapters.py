"""Adapters send a strict JSON schema with the facts and turn every failure into ProviderFailed."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest
from as_helpers import as_settings
from assistant.errors import ProviderFailed
from assistant.llm.anthropic import AnthropicAnswerer
from assistant.llm.base import Ask, answer_schema
from assistant.llm.openrouter import EXTRA_BODY, OpenRouterAnswerer

ASK = Ask(language="en", question="What was my last HbA1c?", history=[],
          facts=[{"id": "F1", "kind": "test_result", "test": "HbA1c", "value": "6.9", "date": "2026-12-10"}])
GOOD = json.dumps({"answer_type": "from_record", "sentences": [{"text": "Your HbA1c was 6.9.", "fact_ids": ["F1"]}]})


def test_schema_is_strict():
    s = answer_schema()
    sent = s["$defs"]["Sentence"]
    assert s["additionalProperties"] is False and sent["additionalProperties"] is False
    assert set(s["required"]) == {"answer_type", "sentences", "results"} and set(sent["required"]) == {"text", "fact_ids"}
    ref = s["$defs"]["ResultRef"]
    assert ref["additionalProperties"] is False and set(ref["required"]) == {"fact_id", "test", "value", "unit"}
    assert "default" not in s["properties"]["results"]


class _Stream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


def _anthropic(texts, stop="end_turn"):
    calls = []

    def stream(**params):
        calls.append(params)
        return _Stream(NS(stop_reason=stop, model="claude-x", content=[NS(type="text", text=texts[len(calls) - 1])],
                          usage=NS(input_tokens=5, output_tokens=7)))

    return NS(messages=NS(stream=stream)), calls


def test_anthropic_request_and_retry():
    client, calls = _anthropic(["not json", GOOD])
    res = AnthropicAnswerer(as_settings(), "k", "claude-x", client=client).answer(ASK)
    assert res.answer.sentences[0].fact_ids == ["F1"] and res.input_tokens == 10
    assert calls[0]["output_config"]["format"]["type"] == "json_schema"
    content = calls[0]["messages"][0]["content"]
    assert '"F1"' in content and "What was my last HbA1c?" in content


def test_anthropic_failures():
    client, _ = _anthropic(["nope", "still nope"])
    with pytest.raises(ProviderFailed):
        AnthropicAnswerer(as_settings(), "k", "claude-x", client=client).answer(ASK)
    client, _ = _anthropic([GOOD], stop="refusal")
    with pytest.raises(ProviderFailed):
        AnthropicAnswerer(as_settings(), "k", "claude-x", client=client).answer(ASK)


def test_openrouter_denies_data_collection():
    pytest.importorskip("openai")  # optional extra (service-openai)
    calls = []

    def create(**kw):
        calls.append(kw)
        return NS(usage=NS(prompt_tokens=3, completion_tokens=4), model="m",
                  choices=[NS(message=NS(content=GOOD, refusal=None))])

    client = NS(chat=NS(completions=NS(create=create)))
    res = OpenRouterAnswerer(as_settings(), "k", "m", client=client).answer(ASK)
    assert res.answer.answer_type == "from_record"
    assert calls[0]["extra_body"] == EXTRA_BODY and EXTRA_BODY["provider"]["data_collection"] == "deny"
    assert calls[0]["response_format"]["json_schema"]["strict"] is True


def test_gemini_parses_and_counts_tokens():
    pytest.importorskip("google.genai")  # optional extra (service-gemini)
    from assistant.llm.gemini import GeminiAnswerer

    calls = []

    def generate_content(**kw):
        calls.append(kw)
        return NS(text=GOOD, usage_metadata=NS(prompt_token_count=9, candidates_token_count=3))

    client = NS(models=NS(generate_content=generate_content))
    res = GeminiAnswerer(as_settings(), "k", "gemini-x", client=client).answer(ASK)
    assert res.answer.sentences[0].text == "Your HbA1c was 6.9." and res.input_tokens == 9
    assert calls[0]["config"].response_mime_type == "application/json"
