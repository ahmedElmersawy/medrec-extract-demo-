"""Response profiles: v1 = exactly the Feature 0 spec JSON (default), v1.1 = the bigger JSON."""

from __future__ import annotations

import json

import httpx
import respx
import svc_docs as d
from fastapi.testclient import TestClient
from svc_helpers import KEY, LAB_EXTRACTION, add_fixture, make_settings, upload

from app.config import Settings
from app.main import create_app
from app.mapper import to_public_v1
from app.services.llm.base import LLMExtraction, LLMExtractionV1, parse_extraction
from app.services.llm.prompt import extraction_schema
from test_svc_mapper import _check, sample_result

V1_KEYS = {"status", "extraction_method", "document_type", "organization", "report_date", "raw_text", "labs",
           "medications"}


def test_default_profile_is_v1():
    assert Settings(_env_file=None).response_profile == "v1"


def test_v1_has_exactly_the_spec_keys(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, response_profile="v1")))
    data = d.pdf([d.LAB_TEXT, None])
    add_fixture(fixtures_dir, data, LAB_EXTRACTION)
    body = upload(c, data).json()
    assert set(body) == V1_KEYS
    assert [set(x) for x in body["labs"]] == [{"test_name", "value", "unit", "reference_range"}] * 3
    assert body["labs"][2]["value"] == "<0.5" and body["report_date"] == "2026-03-04"


def test_v1_snapshot():
    out = to_public_v1(sample_result(), include_raw_text=True).model_dump(mode="json")
    assert set(out) == V1_KEYS
    _check("public_response_v1.json", out)
    assert to_public_v1(sample_result(), include_raw_text=False).raw_text is None


def test_profile_override_on_both_endpoints(fixtures_dir):
    app = create_app(make_settings(fixtures_dir, response_profile="v1"))
    app.state.fetch_resolver = lambda host: ["52.216.0.10"]
    c = TestClient(app)
    data = d.pdf([d.LAB_TEXT])
    assert "routes" in upload_with_profile(c, data, "v1.1")
    assert set(upload_with_profile(c, data, "v1")) == V1_KEYS
    url = "https://b.s3.amazonaws.com/x.pdf"
    with respx.mock:
        respx.get(url).mock(return_value=httpx.Response(200, content=data))
        r11 = c.post("/api/v1/ai/ingest-document", json={"file_url": url, "profile": "v1.1"},
                     headers={"X-Internal-API-Key": KEY}).json()
        r1 = c.post("/api/v1/ai/ingest-document", json={"file_url": url},
                    headers={"X-Internal-API-Key": KEY}).json()
    assert "routes" in r11 and set(r1) == V1_KEYS


def upload_with_profile(c, data, profile):
    return c.post(f"/api/v1/ai/ingest-upload?profile={profile}", files={"file": ("f.pdf", data)},
                  headers={"X-Internal-API-Key": KEY}).json()


def test_v1_llm_schema_has_no_v11_only_fields():
    s = json.dumps(extraction_schema("v1"))
    for field in ("flag", "route", "duration", "instructions", "language", "handwriting_present"):
        assert f'"{field}"' not in s, field
    assert '"flag"' in json.dumps(extraction_schema("v1.1"))


def test_v1_model_output_converts_to_internal():
    v1 = {"document_type": "prescription", "organization": None, "report_date_original": "2026-03-04",
          "labs": [], "medications": [{"name": "Augmentin", "dosage": "1 g", "frequency": "1+0+1", "page": 1}],
          "page_texts": []}
    full = parse_extraction(v1, "v1")
    assert isinstance(full, LLMExtraction) and full.medications[0].route is None
    assert LLMExtractionV1.model_validate(v1).to_full() == full


def test_v1_review_status_travels_in_headers(fixtures_dir):
    c = TestClient(create_app(make_settings(fixtures_dir, response_profile="v1")))
    r = upload(c, d.image("jpeg"))  # unknown file -> mock: document_type other -> review
    assert set(r.json()) == V1_KEYS
    assert r.headers["x-needs-review"] == "true" and "document_type_other" in r.headers["x-review-reasons"]
