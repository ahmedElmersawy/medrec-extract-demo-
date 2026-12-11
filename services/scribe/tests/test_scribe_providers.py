"""Provider requests and answers, with fake transports: right endpoints and fields, retries, no File API."""

from __future__ import annotations

import base64
import json
from types import SimpleNamespace

import httpx
import pytest
from scribe.prompt import audio_schema, visit_schema
from scribe_helpers import chat_answer, client, diarized, med, upload, visit

TURNS = (("A", "Take Metformin 500 mg twice a day."), ("B", "OK doctor."))
V = visit(medications=[med("Metformin", "Take Metformin 500 mg twice a day", dosage="500 mg",
                           frequency="twice a day")])


def test_openai_diarize_request():
    seen = []

    def handler(req: httpx.Request):
        seen.append(req)
        if req.url.path == "/v1/audio/transcriptions":
            return httpx.Response(200, json=diarized(*TURNS))
        return httpx.Response(200, json=chat_answer(V))

    c = client(handler, stt_provider="openai", openai_api_key="sk-x", llm_provider="openai_compatible",
               llm_model="gpt-test", language_hint="ar")
    d = upload(c, language_hint="ar").json()
    stt_body = seen[0].content.decode("latin-1")
    for part in ('name="model"', "gpt-4o-transcribe-diarize", "diarized_json", 'name="chunking_strategy"',
                 'name="language"'):
        assert part in stt_body
    assert seen[0].headers["authorization"] == "Bearer sk-x"
    chat = json.loads(seen[1].content)
    assert chat["response_format"]["json_schema"]["strict"] is True and chat["model"] == "gpt-test"
    assert d["medications"][0]["name"] == "Metformin" and d["processing"]["audio_seconds"] == 42.0
    assert d["processing"]["input_tokens"] == 100 and d["processing"]["mock"] is False


def test_groq_whisper_and_retry_on_429():
    calls = {"n": 0}

    def handler(req: httpx.Request):
        if req.url.host == "api.groq.com":
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(429)
            assert b"verbose_json" in req.content and b"whisper-large-v3-turbo" in req.content
            return httpx.Response(200, json={"text": "t", "segments": [{"text": t} for _, t in TURNS]})
        return httpx.Response(200, json=chat_answer(V))

    c = client(handler, stt_provider="openai_compatible", stt_base_url="https://api.groq.com/openai/v1",
               stt_api_key="gk", stt_model="whisper-large-v3-turbo", llm_provider="openai_compatible",
               llm_model="m", llm_api_key="lk")
    d = upload(c).json()
    assert calls["n"] == 2 and "speakers_not_separated" in d["review_reasons"]


def test_elevenlabs_words_grouped_by_speaker():
    words = []
    for spk, text in TURNS:
        for i, w in enumerate(text.split()):
            if i:
                words.append({"text": " ", "type": "spacing", "speaker_id": spk})
            words.append({"text": w, "type": "word", "speaker_id": spk, "start": 1.0, "end": 2.0})
    seen = []

    def handler(req: httpx.Request):
        seen.append(req)
        if req.url.host == "api.elevenlabs.io":
            return httpx.Response(200, json={"language_code": "eng", "text": "x", "words": words})
        return httpx.Response(200, json=chat_answer(V))

    c = client(handler, stt_provider="elevenlabs", elevenlabs_api_key="ek", llm_provider="openai_compatible",
               llm_model="m", openai_api_key="ok")
    d = upload(c).json()
    assert seen[0].headers["xi-api-key"] == "ek" and seen[0].url.params["enable_logging"] == "false"
    assert b"scribe_v2" in seen[0].content and b'name="diarize"' in seen[0].content
    segs = d["transcript"]["segments"]
    assert [s["text"] for s in segs] == [t for _, t in TURNS] and segs[0]["role"] == "doctor"


def test_invalid_json_retried_then_error_without_echo():
    answers = iter([{"choices": [{"finish_reason": "stop", "message": {"content": "not json"}}]},
                    chat_answer(V)])

    def handler(req: httpx.Request):
        if req.url.path.endswith("/audio/transcriptions"):
            return httpx.Response(200, json=diarized(*TURNS))
        return httpx.Response(200, json=next(answers))

    kw = {"stt_provider": "openai", "openai_api_key": "k", "llm_provider": "openai_compatible", "llm_model": "m"}
    assert upload(client(handler, **kw)).status_code == 200

    def bad(req: httpx.Request):
        if req.url.path.endswith("/audio/transcriptions"):
            return httpx.Response(400, json={"error": {"message": "SECRET-BODY"}})
        return httpx.Response(200, json=chat_answer(V))

    r = upload(client(bad, **kw))
    assert r.status_code == 502 and "SECRET-BODY" not in r.text


def test_gemini_audio_inline_never_file_api():
    seen = []
    answer = {"language": "en", "transcript": [{"speaker": s, "text": t} for s, t in TURNS], "visit": V}

    def handler(req: httpx.Request):
        seen.append(req)
        assert "/upload/" not in req.url.path and "/files" not in req.url.path
        return httpx.Response(200, json={"modelVersion": "gemini-test", "usageMetadata": {
            "promptTokenCount": 9000, "candidatesTokenCount": 700},
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": json.dumps(answer)}]}}]})

    c = client(handler, approach="A", audio_provider="gemini", gemini_api_key="gk", audio_model="gemini-x")
    d = upload(c, summary_language="en").json()
    body = json.loads(seen[0].content)
    part = body["contents"][0]["parts"][0]["inlineData"]
    assert part["mimeType"] == "audio/wav" and base64.b64decode(part["data"])[:4] == b"RIFF"
    assert body["generationConfig"]["responseJsonSchema"] == audio_schema()
    assert seen[0].url.path.endswith("/gemini-x:generateContent") and seen[0].headers["x-goog-api-key"] == "gk"
    assert d["processing"]["approach"] == "A" and d["medications"][0]["name"] == "Metformin"
    assert d["processing"]["output_tokens"] == 700


def test_anthropic_structured_output():
    calls = []

    class Stream:
        def __init__(self, **params):
            calls.append(params)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get_final_message(self):
            return SimpleNamespace(model="claude-test", stop_reason="end_turn",
                                   usage=SimpleNamespace(input_tokens=10, output_tokens=5),
                                   content=[SimpleNamespace(type="text", text=json.dumps(V))])

    fake = SimpleNamespace(messages=SimpleNamespace(stream=lambda **p: Stream(**p)))

    def handler(req):
        return httpx.Response(200, json=diarized(*TURNS))

    c = client(handler, anthropic_client=fake, stt_provider="openai", openai_api_key="k",
               llm_provider="anthropic", llm_model="claude-test")
    d = upload(c).json()
    assert calls[0]["output_config"]["format"]["schema"] == visit_schema() and calls[0]["model"] == "claude-test"
    assert d["medications"][0]["name"] == "Metformin" and d["processing"]["llm_model"] == "claude-test"


@pytest.mark.parametrize("schema", [visit_schema(), audio_schema()])
def test_schemas_are_strict(schema):
    text = json.dumps(schema)
    assert "$ref" not in text and "$defs" not in text

    def walk(n):
        if isinstance(n, dict):
            if n.get("type") == "object" and "properties" in n:
                assert n["additionalProperties"] is False and set(n["required"]) == set(n["properties"])
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)

    walk(schema)
