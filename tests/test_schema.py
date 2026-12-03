import json
import os

import pytest
from pydantic import ValidationError

from medrec.schema import BBox, DocumentExtraction, LLMExtraction, LLMExtractionWithBox


def test_bbox_bounds():
    BBox(page=1, x0=0, y0=0, x1=1, y1=1)
    with pytest.raises(ValidationError):
        BBox(page=1, x0=0, y0=0, x1=1.5, y1=1)
    with pytest.raises(ValidationError):
        BBox(page=0, x0=0, y0=0, x1=1, y1=1)


def _walk(schema):
    if isinstance(schema, dict):
        yield schema
        for v in schema.values():
            yield from _walk(v)
    elif isinstance(schema, list):
        for v in schema:
            yield from _walk(v)


@pytest.mark.parametrize("model", [LLMExtraction, LLMExtractionWithBox])
def test_llm_schema_asks_only_for_raw_reads(model):
    schema = model.model_json_schema()
    props = set()
    for node in _walk(schema):
        props |= set(node.get("properties", {}))
    # The model must NOT be asked for anything code computes.
    for forbidden in ("value_numeric", "flag_computed", "ref_low", "ref_high", "test_name_canonical",
                      "report_date", "needs_review"):
        assert forbidden not in props
    for node in _walk(schema):
        if node.get("type") == "object" and "properties" in node:
            assert node.get("additionalProperties") is False
