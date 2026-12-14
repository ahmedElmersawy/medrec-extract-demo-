"""Mock provider: answers from fixture JSON keyed by the file's SHA-256. No network, no key.

Fixture file: `<fixtures_dir>/<sha256>.json`, an `LLMExtraction` object for the whole document.
Each call gets only the items on the pages it was asked about, like a real per-batch call.
Unknown files get an empty result with document_type "other" (fail closed: it triggers review).
"""

from __future__ import annotations

import json
from pathlib import Path

from app.errors import ServiceError
from app.services.llm.base import (
    CallContext,
    ImageInput,
    LLMCallResult,
    LLMExtraction,
    LLMProvider,
    TextInput,
    Usage,
    parse_extraction,
)

DEFAULT_FIXTURES = Path(__file__).resolve().parents[3] / "tests" / "fixtures" / "mock"


class MockProvider(LLMProvider):
    name = "mock"
    text_model = "mock"
    vision_model = "mock"

    def __init__(self, fixtures_dir: Path | None = None) -> None:
        self.fixtures_dir = fixtures_dir or DEFAULT_FIXTURES

    def _fixture(self, sha: str) -> LLMExtraction | None:
        path = self.fixtures_dir / f"{sha}.json"
        if not path.is_file():
            return None
        try:
            return LLMExtraction.model_validate(json.loads(path.read_text(encoding="utf-8")))
        except Exception as e:  # a broken fixture is a provider failure, never "success"
            raise ServiceError("provider_error", "Mock fixture failed schema validation.") from e

    def _answer(self, pages: list[int], ctx: CallContext, model: str) -> LLMCallResult:
        fx = self._fixture(ctx.doc_sha256)
        if fx is None:
            ext = LLMExtraction(document_type="other", language=None, organization=None,
                                report_date_original=None, handwriting_present=False, labs=[], medications=[])
        else:
            want = set(pages)
            ext = fx.model_copy(update={
                "labs": [x for x in fx.labs if x.page in want],
                "medications": [x for x in fx.medications if x.page in want],
                "allergies": [x for x in fx.allergies if x.page in want],
                "conditions": [x for x in fx.conditions if x.page in want],
                "page_texts": [x for x in fx.page_texts if x.page in want] if ctx.include_raw_text else [],
            })
        if ctx.profile == "v1":  # behave like a model asked for the small schema: v1.1-only fields are absent
            ext = parse_extraction(ext.model_dump(include={"document_type", "organization", "report_date_original",
                                                           "page_texts"}) | {
                "labs": [{k: x[k] for k in ("test_name", "value", "unit", "reference_range", "page")}
                         for x in ext.model_dump()["labs"]],
                "medications": [{k: x[k] for k in ("name", "dosage", "frequency", "page")}
                                for x in ext.model_dump()["medications"]]}, "v1")
        return LLMCallResult(extraction=ext, usage=Usage(model=model))

    def extract_from_text(self, inp: TextInput, ctx: CallContext) -> LLMCallResult:
        return self._answer([p for p, _ in inp.pages], ctx, self.text_model)

    def extract_from_images(self, inp: ImageInput, ctx: CallContext) -> LLMCallResult:
        return self._answer([p for p, _, _ in inp.pages], ctx, self.vision_model)
