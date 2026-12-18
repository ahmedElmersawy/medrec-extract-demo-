"""Shared by the brief tests: made-up patient -> Layer 1 record (the real build) -> brief request."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for p in (ROOT / "services" / "record", ROOT):
    if str(p) not in sys.path:
        sys.path.append(str(p))

from brief.config import Settings
from brief.main import create_app
from brief.schemas import VisitBriefRequest
from fastapi.testclient import TestClient
from patients import AS_OF, Patient
from record.build import build_record
from record.schemas import BuildRecordRequest

KEY = "test-internal-key"
H = {"X-Internal-API-Key": KEY}
AS_OF_DATE = date.fromisoformat(AS_OF)


def brief_client(**kw) -> TestClient:
    return TestClient(create_app(Settings(_env_file=None, internal_api_key=KEY, **kw)))


def record_for(p: Patient):
    return build_record(BuildRecordRequest(documents=p.documents), request_id="t", max_documents=500,
                        max_items=50000)


def request_for(p: Patient, **options) -> VisitBriefRequest:
    rec = record_for(p)
    keys = {m.name: m.medication_key for m in rec.medications}
    tkeys = {t.name: t.test_key for t in rec.tests}
    patient = dict(p.patient)
    patient["confirmed_medications"] = [keys[n] for n in p.confirm]
    if "pin" in p.expect:
        patient["pinned_tests"] = [tkeys[p.expect["pin"]]]
    if "hide" in p.expect:
        patient["hidden_tests"] = [tkeys[p.expect["hide"]]]
    # The older suites test the two-page layout without suggested questions; test_window_questions.py tests the
    # one-page brief with suggestions (the defaults).
    opts = {"as_of": AS_OF, "one_page": False, "suggest_questions": False, **p.options, **options}
    return VisitBriefRequest.model_validate({"record": rec.model_dump(), "patient": patient, "visits": p.visits,
                                             "options": opts})
