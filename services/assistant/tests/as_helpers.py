"""Helpers shared by assistant tests. Every patient and document here is made up."""

from __future__ import annotations

import json

from assistant.config import Settings
from assistant.errors import ProviderFailed
from assistant.llm.base import Answer, Answerer, AnswerResult, Ask
from assistant.main import create_app
from fastapi.testclient import TestClient
from record.build import build_record
from record.schemas import BuildRecordRequest

KEY = "test-internal-key"
H = {"X-Internal-API-Key": KEY, "X-Patient-Consent": "store,ai,abroad"}  # tests use made-up records


def as_settings(**kw) -> Settings:
    return Settings(_env_file=None, internal_api_key=KEY, **kw)


def as_client(answerer: Answerer | None = None, embedder=None, **kw) -> TestClient:
    return TestClient(create_app(as_settings(**kw), answerer=answerer, embedder=embedder))


def _lab(name, value, unit, rng=None, flag=None, page=None) -> dict:
    return {"test_name": name, "value": value, "unit": unit, "reference_range": rng, "flag": flag, "page": page}


def _doc(doc_id, date, document_type="laboratory_report", **items) -> dict:
    return {"document_id": doc_id, "extraction": {"document_type": document_type, "report_date": date,
                                                  "organization": "Fictional Lab (synthetic)", **items}}


def record(**kw) -> dict:
    """A made-up patient: two HbA1c results, two medicines, an allergy, a condition, a blood pressure reading."""
    docs = [
        _doc("doc_lab_0914", "2026-09-14", labs=[_lab("HbA1c", "7.8", "%", "4.0 - 5.6", "H", page=1),
                                                 _lab("LDL Cholesterol", "3.4", "mmol/L", "< 3.0", page=1)]),
        _doc("doc_lab_1210", "2026-12-10", needs_review=kw.get("needs_review", False),
             labs=[_lab("HbA1c", "6.9", "%", "4.0 - 5.6", "H", page=2)]),
        _doc("doc_rx_1001", "2026-10-01", "prescription",
             medications=[{"name": "Metformin 500 mg", "dosage": "500 mg", "frequency": "1+0+1", "page": 1},
                          {"name": "Atorvastatin 20 mg", "dosage": "20 mg", "frequency": "once daily", "page": 1}]),
        _doc("doc_sum_0210", "2026-02-10", "other",
             allergies=[{"substance": "Penicillin", "reactions": "Hives", "clinical_status": "active", "page": 3}],
             conditions=[{"name": "Type 2 diabetes mellitus", "clinical_status": "active", "page": 3}],
             vitals=[{"name": "Systolic blood pressure", "value": "132", "unit": "mmHg",
                      "measured_at": "2026-02-10"}]),
    ]
    r = build_record(BuildRecordRequest(documents=docs), request_id="r", max_documents=50, max_items=5000)
    return json.loads(r.model_dump_json())


def body(question: str, language: str = "en", **kw) -> dict:
    return {"question": question, "language": language, "record": kw.pop("rec", None) or record(), **kw}


class Scripted(Answerer):
    """Returns a fixed answer (built from the facts it is shown) and remembers what it was asked."""

    name = "scripted"
    model = "scripted-1"

    def __init__(self, make=None, fail: str | None = None) -> None:
        self.make = make
        self.fail = fail
        self.asks: list[Ask] = []

    def answer(self, ask: Ask) -> AnswerResult:
        self.asks.append(ask)
        if self.fail:
            raise ProviderFailed(self.fail)
        return AnswerResult(Answer.model_validate(self.make(ask)), self.model, 11, 7)


def fact(ask: Ask, kind: str, **match) -> dict:
    return next(f for f in ask.facts if f["kind"] == kind and all(f.get(k) == v for k, v in match.items()))


def one(text: str, *ids: str) -> dict:
    return {"answer_type": "from_record", "sentences": [{"text": text, "fact_ids": list(ids)}]}
