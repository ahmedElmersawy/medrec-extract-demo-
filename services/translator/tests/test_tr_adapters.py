"""Adapters send a strict JSON schema and the names only, and turn every failure into ProviderFailed."""

from __future__ import annotations

import json
from types import SimpleNamespace as NS

import pytest
from tr_helpers import tr_settings

from translator.errors import ProviderFailed
from translator.llm.anthropic import AnthropicExplainer
from translator.llm.base import AskItem, answer_schema
from translator.llm.openrouter import EXTRA_BODY, OpenRouterExplainer

ITEMS = [AskItem(item_id="lab-0", kind="lab_test", name="Hemoglobin", unit="g/dL", position="above_range")]
GOOD = json.dumps({"items": [{"item_id": "lab-0", "about": "Carries oxygen.", "general_context": None}]})


def test_schema_is_strict():
    s = answer_schema()
    item = s["$defs"]["AnswerItem"]
    assert s["additionalProperties"] is False and item["additionalProperties"] is False
    assert set(item["required"]) == {"item_id", "about", "general_context"}


class _Stream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


def _anthropic(texts):
    calls = []

    def stream(**params):
        calls.append(params)
        t = texts[len(calls) - 1]
        return _Stream(NS(stop_reason="end_turn", model="claude-x", content=[NS(type="text", text=t)],
                          usage=NS(input_tokens=5, output_tokens=7)))

    return NS(messages=NS(stream=stream)), calls


def test_anthropic_request_and_retry():
    client, calls = _anthropic(["not json", GOOD])
    res = AnthropicExplainer(tr_settings(), "k", "claude-x", client=client).explain(ITEMS, "en")
    assert res.answer.items[0].about == "Carries oxygen." and res.input_tokens == 10
    assert calls[0]["output_config"]["format"]["type"] == "json_schema"
    assert "Hemoglobin" in calls[0]["messages"][0]["content"]


def test_anthropic_invalid_twice_fails():
    client, _ = _anthropic(["nope", "still nope"])
    with pytest.raises(ProviderFailed):
        AnthropicExplainer(tr_settings(), "k", "claude-x", client=client).explain(ITEMS, "en")


def test_openrouter_denies_data_collection():
    pytest.importorskip("openai")  # optional extra (service-openai)
    calls = []

    def create(**kw):
        calls.append(kw)
        return NS(usage=NS(prompt_tokens=3, completion_tokens=4), model="m",
                  choices=[NS(message=NS(content=GOOD, refusal=None))])

    client = NS(chat=NS(completions=NS(create=create)))
    res = OpenRouterExplainer(tr_settings(), "k", "m", client=client).explain(ITEMS, "ar")
    assert res.answer.items[0].item_id == "lab-0"
    assert calls[0]["extra_body"] == EXTRA_BODY and EXTRA_BODY["provider"]["data_collection"] == "deny"
    assert calls[0]["response_format"]["json_schema"]["strict"] is True
