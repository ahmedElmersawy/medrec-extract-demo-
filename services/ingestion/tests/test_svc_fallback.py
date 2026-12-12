"""Backup model: when the main model fails or times out, the same pages go to the backup model."""

from __future__ import annotations

import pytest
import svc_docs as d
from fastapi.testclient import TestClient
from pydantic import SecretStr
from svc_helpers import LAB_EXTRACTION, make_settings, upload

from app.errors import ServiceError
from app.main import create_app
from app.services.llm import build_provider
from app.services.llm.base import CallContext, LLMCallResult, LLMExtraction, LLMProvider, Usage
from app.services.llm.fallback import FallbackProvider


class Stub(LLMProvider):
    def __init__(self, name: str, model: str, fail: str | None = None) -> None:
        self.name, self.text_model, self.vision_model, self.fail, self.calls = name, model, model, fail, 0

    def _answer(self) -> LLMCallResult:
        self.calls += 1
        if self.fail:
            raise ServiceError(self.fail, "stub failure")
        return LLMCallResult(LLMExtraction.model_validate(LAB_EXTRACTION), Usage(model=self.vision_model,
                                                                                 input_tokens=10, output_tokens=5))

    def extract_from_text(self, inp, ctx):  # noqa: ANN001,ANN201
        return self._answer()

    def extract_from_images(self, inp, ctx):  # noqa: ANN001,ANN201
        return self._answer()


CTX = CallContext(request_id="r", doc_sha256="x", include_raw_text=False, profile="v1.1")


@pytest.mark.parametrize("code", ["provider_timeout", "provider_error"])
def test_backup_answers_when_main_fails(code):
    main, backup = Stub("gemini", "main-model", fail=code), Stub("anthropic", "backup-model")
    res = FallbackProvider(main, backup).extract_from_images(None, CTX)  # type: ignore[arg-type]
    assert main.calls == backup.calls == 1 and res.used_backup
    assert res.usage.model == "backup-model" and res.usage.model_requested == "main-model"  # cost of who answered


def test_main_success_never_calls_backup():
    main, backup = Stub("gemini", "main-model"), Stub("anthropic", "backup-model")
    res = FallbackProvider(main, backup).extract_from_text(None, CTX)  # type: ignore[arg-type]
    assert backup.calls == 0 and not res.used_backup


def test_other_errors_do_not_switch_and_backup_failure_fails_closed():
    main, backup = Stub("gemini", "m", fail="corrupt_file"), Stub("anthropic", "b")
    with pytest.raises(ServiceError) as e:
        FallbackProvider(main, backup).extract_from_images(None, CTX)  # type: ignore[arg-type]
    assert e.value.error_code == "corrupt_file" and backup.calls == 0
    main, backup = Stub("gemini", "m", fail="provider_timeout"), Stub("anthropic", "b", fail="provider_error")
    with pytest.raises(ServiceError) as e:
        FallbackProvider(main, backup).extract_from_images(None, CTX)  # type: ignore[arg-type]
    assert e.value.error_code == "provider_error"


def test_build_wraps_only_with_a_backup_key():
    s = make_settings(llm_provider="gemini", gemini_api_key=SecretStr("g"), text_model="m", vision_model="m",
                      fallback_provider="anthropic", fallback_text_model="b", fallback_vision_model="b")
    assert not isinstance(build_provider(s)[0], FallbackProvider)  # no Anthropic key: backup disabled
    s = s.model_copy(update={"anthropic_api_key": SecretStr("a")})
    p, _ = build_provider(s)
    assert isinstance(p, FallbackProvider) and p.backup.name == "anthropic" and p.vision_model == "m"


def test_response_says_a_backup_answered():
    main, backup = Stub("gemini", "main-model", fail="provider_timeout"), Stub("anthropic", "backup-model")
    client = TestClient(create_app(make_settings(), provider=FallbackProvider(main, backup)))
    body = upload(client, d.image("jpeg", noise=True)).json()
    assert body["status"] == "success" and len(body["labs"]) == len(LAB_EXTRACTION["labs"])
    assert any(w.startswith("backup_model_used") for w in body["warnings"])
