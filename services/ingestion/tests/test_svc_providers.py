"""Provider adapters against fake SDK clients (no network): request shape, structured output schema,
fallbacks, usage, validation retry, refusal/timeout mapping, and errors through the endpoint."""

from __future__ import annotations

import json
from contextlib import contextmanager
from types import SimpleNamespace

import anthropic
import httpx2
import pytest
import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import LAB_EXTRACTION, make_settings, upload

from app.errors import ServiceError
from app.main import create_app
from app.services.llm.anthropic_provider import FALLBACK_BETA, AnthropicProvider
from app.services.llm.base import CallContext, ImageInput, TextInput
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.openrouter_provider import OpenRouterProvider
from app.services.llm.prompt import extraction_schema

CTX = CallContext(request_id="r", doc_sha256="0" * 64, include_raw_text=True)
GOOD = json.dumps(LAB_EXTRACTION)


def msg(text: str = GOOD, stop: str = "end_turn", model: str = "claude-haiku-5-5"):
    return SimpleNamespace(stop_reason=stop, model=model, content=[SimpleNamespace(type="text", text=text)],
                           usage=SimpleNamespace(input_tokens=1000, output_tokens=200, cache_read_input_tokens=0,
                                                 cache_creation_input_tokens=0))


class _FakeStream:
    """Iterable like the SDK's stream (one event), then get_final_message()."""

    def __init__(self, msg):
        self.msg = msg

    def __iter__(self):
        return iter([SimpleNamespace(type="message_start")])

    def get_final_message(self):
        return self.msg


class FakeAnthropic:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls: list[dict] = []
        self.messages = SimpleNamespace(stream=self._stream("messages"))
        self.beta = SimpleNamespace(messages=SimpleNamespace(stream=self._stream("beta")))

    def _stream(self, surface):
        @contextmanager
        def stream(**params):
            self.calls.append({"surface": surface, **params})
            r = self.replies.pop(0)
            if isinstance(r, Exception):
                raise r
            yield _FakeStream(r)
        return stream


def provider(replies, **kw):
    s = make_settings(anthropic_api_key="sk-test", **kw)
    fake = FakeAnthropic(replies)
    return AnthropicProvider(s, "claude-haiku-5-5", "claude-sonnet-5-5", client=fake), fake


def test_schema_is_strict():
    def walk(n):
        if isinstance(n, dict):
            assert not {"minimum", "default", "maxLength"} & set(n)
            if n.get("type") == "object" and "properties" in n:
                assert n["additionalProperties"] is False and set(n["required"]) == set(n["properties"])
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(extraction_schema())


def test_text_call_shape_and_usage():
    p, fake = provider([msg()])
    res = p.extract_from_text(TextInput(source="pdf", pages=[(1, "Hemoglobin 13.5"), (2, "CRP <0.5")]), CTX)
    call = fake.calls[0]
    assert call["surface"] == "messages" and call["model"] == "claude-haiku-5-5"  # Haiku: no fallbacks
    assert call["output_config"]["format"]["type"] == "json_schema" and call["output_config"]["effort"] == "low"
    assert "Copy, do not interpret" in call["system"]
    user = call["messages"][0]["content"][0]["text"]
    assert '<page number="1">' in user and "Leave page_texts empty" in user
    assert (res.usage.input_tokens, res.usage.output_tokens, res.retried) == (1000, 200, False)
    assert res.usage.ttft_ms is not None and res.usage.stop_reason == "end_turn" and res.usage.model_requested == "claude-haiku-5-5"
    assert [x.value for x in res.extraction.labs] == ["13.5", "13.8", "<0.5"]


def test_vision_call_uses_fallbacks_and_records_serving_model():
    p, fake = provider([msg(model="claude-opus-5")])  # the API answered with its fallback model
    res = p.extract_from_images(ImageInput(pages=[(3, b"\x89PNG", "image/png"), (4, b"\xff\xd8", "image/jpeg")]), CTX)
    call = fake.calls[0]
    assert call["surface"] == "beta" and call["betas"] == [FALLBACK_BETA] and call["fallbacks"] == "default"
    assert call["model"] == "claude-sonnet-5-5" and call["output_config"]["effort"] == "medium"
    blocks = call["messages"][0]["content"]
    assert [b["type"] for b in blocks] == ["text", "image", "text", "image", "text"]
    assert blocks[1]["source"]["media_type"] == "image/png" and "pages 3, 4" in blocks[-1]["text"]
    assert "verbatim transcription" in blocks[-1]["text"]
    assert res.usage.model == "claude-opus-5"


def test_fallbacks_can_be_disabled():
    p, fake = provider([msg()], llm_server_fallbacks=False)
    p.extract_from_images(ImageInput(pages=[(1, b"x", "image/png")]), CTX)
    assert fake.calls[0]["surface"] == "messages" and "fallbacks" not in fake.calls[0]


def test_invalid_output_retried_once_then_ok():
    p, fake = provider([msg("not json"), msg()])
    res = p.extract_from_text(TextInput(source="pdf", pages=[(1, "x")]), CTX)
    assert res.retried and len(fake.calls) == 2 and res.usage.input_tokens == 2000  # both attempts billed


@pytest.mark.parametrize("replies,code", [
    ([msg("{}"), msg('{"labs": 1}')], "provider_error"),        # invalid twice
    ([msg(stop="max_tokens"), msg(stop="max_tokens")], "provider_error"),
    ([msg(stop="refusal")], "provider_error"),
    ([anthropic.APITimeoutError(request=httpx2.Request("POST", "https://api.anthropic.com"))], "provider_timeout"),
    ([anthropic.APIConnectionError(request=httpx2.Request("POST", "https://api.anthropic.com"))], "provider_error"),
])
def test_failures_map_to_codes(replies, code):
    p, _ = provider(replies)
    with pytest.raises(ServiceError) as e:
        p.extract_from_text(TextInput(source="pdf", pages=[(1, "x")]), CTX)
    assert e.value.error_code == code


def test_provider_errors_through_endpoint(fixtures_dir):
    for exc, status, code in [(ServiceError("provider_error", "x"), 502, "provider_error"),
                              (ServiceError("provider_timeout", "x"), 504, "provider_timeout")]:
        app = create_app(make_settings(fixtures_dir))

        def boom(*a, exc=exc, **k):
            raise exc

        app.state.provider.extract_from_images = boom
        r = upload(TestClient(app), d.image("png"))
        assert (r.status_code, r.json()["error_code"]) == (status, code)


class FakeOpenAI:
    def __init__(self, contents):
        self.contents = list(contents)
        self.calls: list[dict] = []
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, **params):
        self.calls.append(params)
        c = self.contents.pop(0)
        return SimpleNamespace(model=params["model"], usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5),
                               choices=[SimpleNamespace(finish_reason="stop",
                                                        message=SimpleNamespace(content=c, refusal=None))])


def test_openai_adapter_shape_and_retry():
    fake = FakeOpenAI(["oops", GOOD])
    p = OpenAIProvider(make_settings(), "text-model-x", "vision-model-y", client=fake)
    res = p.extract_from_images(ImageInput(pages=[(1, b"\xff\xd8", "image/jpeg")]), CTX)
    call = fake.calls[0]
    assert call["model"] == "vision-model-y" and call["response_format"]["json_schema"]["strict"] is True
    img = call["messages"][1]["content"][1]
    assert img["type"] == "image_url" and img["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert res.retried and res.usage.input_tokens == 20 and len(res.extraction.labs) == 3


class FakeGemini:
    def __init__(self, texts):
        self.texts = list(texts)
        self.calls: list[dict] = []
        self.models = SimpleNamespace(generate_content=self.generate)

    def generate(self, *, model, contents, config):
        self.calls.append({"model": model, "contents": contents, "config": config})
        return SimpleNamespace(text=self.texts.pop(0), model_version=model,
                               usage_metadata=SimpleNamespace(prompt_token_count=100, candidates_token_count=40,
                                                              thoughts_token_count=10, cached_content_token_count=0),
                               candidates=[SimpleNamespace(finish_reason="STOP")])


def test_gemini_adapter_shape_and_retry():
    from app.services.llm.gemini_provider import GeminiProvider

    fake = FakeGemini(["not json", GOOD])
    p = GeminiProvider(make_settings(), "gem-text", "gem-vision", client=fake)
    res = p.extract_from_images(ImageInput(pages=[(2, b"\xff\xd8", "image/jpeg")]), CTX)
    call = fake.calls[0]
    assert call["model"] == "gem-vision" and call["config"].response_json_schema == extraction_schema()
    assert call["config"].system_instruction.startswith("You extract structured data")
    assert call["contents"][0] == "Page 2:" and "pages 2" in call["contents"][-1]
    assert res.retried and res.usage.input_tokens == 200 and res.usage.output_tokens == 100
    assert len(res.extraction.labs) == 3


def test_gemini_selected_from_key():
    from app.services.llm import resolve_provider

    c = resolve_provider(make_settings(llm_provider="gemini", gemini_api_key="g-test"))
    assert (c.name, c.text_model, c.vision_model) == ("gemini", "gemini-3.5-flash-lite", "gemini-3.5-flash-lite")


def test_gemini_retries_transient_errors():
    from app.services.llm.gemini_provider import GeminiProvider

    class Busy(Exception):
        code = 503

    fake = FakeGemini([GOOD])
    real = fake.generate
    calls = {"n": 0}

    def flaky(**kw):
        calls["n"] += 1
        if calls["n"] < 3:
            raise Busy()
        return real(**kw)

    fake.models = SimpleNamespace(generate_content=flaky)
    p = GeminiProvider(make_settings(), "t", "v", client=fake)
    p.backoff_seconds = 0
    assert len(p.extract_from_text(TextInput(source="pdf", pages=[(1, "x")]), CTX).extraction.labs) == 3
    assert calls["n"] == 3
    class Bad(Exception):
        code = 400

    fake.models = SimpleNamespace(generate_content=lambda **kw: (_ for _ in ()).throw(Bad()))
    with pytest.raises(ServiceError):
        p.extract_from_text(TextInput(source="pdf", pages=[(1, "x")]), CTX)


def test_openrouter_adapter_routes_safely():
    fake = FakeOpenAI([GOOD])
    p = OpenRouterProvider(make_settings(), "google/gemini-3.5-flash-lite", "anthropic/claude-sonnet-5-5", client=fake)
    p.extract_from_images(ImageInput(pages=[(1, b"\xff\xd8", "image/jpeg")]), CTX)
    call = fake.calls[0]
    assert call["model"] == "anthropic/claude-sonnet-5-5"
    assert call["response_format"]["json_schema"]["strict"] is True
    # only hosts that honour structured output and do not keep or train on the data
    assert call["extra_body"]["provider"] == {"require_parameters": True, "data_collection": "deny"}


def test_openai_adapter_sends_no_router_fields():
    fake = FakeOpenAI([GOOD])
    OpenAIProvider(make_settings(), "t", "v", client=fake).extract_from_text(TextInput(source="pdf", pages=[(1, "x")]), CTX)
    assert "extra_body" not in fake.calls[0]


def test_openrouter_selected_from_key_needs_models():
    from app.services.llm import resolve_provider

    s = make_settings(llm_provider="openrouter", openrouter_api_key="k", text_model="google/gemini-3.5-flash-lite",
                      vision_model="anthropic/claude-sonnet-5-5")
    c = resolve_provider(s)
    assert (c.name, c.fell_back_to_mock, c.vision_model) == ("openrouter", False, "anthropic/claude-sonnet-5-5")
    assert s.openrouter_base_url == "https://openrouter.ai/api/v1"
    with pytest.raises(ValueError):
        resolve_provider(make_settings(llm_provider="openrouter", openrouter_api_key="k"))
    assert resolve_provider(make_settings(llm_provider="openrouter")).fell_back_to_mock  # no key -> mock


def test_router_model_ids_are_priced():
    from medrec.costs import llm_cost

    for mid in ("anthropic/claude-sonnet-5-5", "anthropic/claude-sonnet-5.5", "google/gemini-3.5-flash-lite"):
        assert llm_cost(mid, input_tokens=1_000_000, output_tokens=0).priced, mid
    assert llm_cost("anthropic/claude-sonnet-5-5", input_tokens=1_000_000, output_tokens=0).usd == 2.0
