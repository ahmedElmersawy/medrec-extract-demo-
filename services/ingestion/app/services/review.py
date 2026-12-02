"""Deterministic review triggers (in code, never from the LLM). D49."""

from __future__ import annotations

from medrec.catalog import normalize_name, normalize_unit
from medrec.parsing import normalize_digits

from app.services.result import ExtractionResult
from app.services.router_engine import GARBLED_REASONS

PLACEHOLDERS = {"", "-", "--", "—", "–", "n/a", "na", "null", "none", "nil", "."}


def present(v: str | None) -> bool:
    return v is not None and v.strip().casefold() not in PLACEHOLDERS


def _value_key(v: str) -> str:
    return normalize_digits(v).replace(" ", "").casefold()


def review_reasons(r: ExtractionResult, *, mock_provider: bool) -> list[str]:
    reasons: list[str] = list(r.review_reasons)

    def add(code: str) -> None:
        if code not in reasons:
            reasons.append(code)

    if mock_provider:
        add("mock_provider")
    if any(rt.branch == "vision" and rt.reason in GARBLED_REASONS for rt in r.routes):
        add("text_layer_garbled_fallback_to_vision")
    for lab in r.labs:
        if present(lab.value) and not present(lab.test_name):
            add("lab_value_without_test_name")
        if present(lab.test_name) and not present(lab.value):
            add("lab_test_name_without_value")
    seen: dict[tuple[str, str], str] = {}
    for lab in r.labs:
        if not (present(lab.test_name) and present(lab.value)):
            continue
        key = (normalize_name(lab.test_name or ""), normalize_unit(lab.unit or ""))
        val = _value_key(lab.value or "")
        if key in seen and seen[key] != val:
            add("duplicate_test_conflicting_values")
        seen.setdefault(key, val)
    for med in r.medications:
        if present(med.name) and not (present(med.dosage) and present(med.frequency)):
            add("medication_missing_dosage_or_frequency")
    if r.handwriting_present:
        add("handwriting_present")
    if r.retried:
        add("model_output_retried")
    if r.document_type == "other":
        add("document_type_other")
    if r.document_type in ("laboratory_report", "prescription") and not (r.labs or r.medications):
        add("no_items_extracted")  # fail closed: never an empty-but-clean success
    return reasons
