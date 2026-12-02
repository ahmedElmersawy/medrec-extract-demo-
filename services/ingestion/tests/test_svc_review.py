"""Each deterministic review trigger fires on a crafted internal result (and only then)."""

from __future__ import annotations

import pytest

from app.services.result import CallStats, ExtractionResult, Lab, Medication, PageRoute
from app.services.review import review_reasons


def clean() -> ExtractionResult:
    return ExtractionResult(
        source_kind="pdf", page_count=1, routes=[PageRoute(1, "pdf_text", "text_layer_ok")],
        document_type="laboratory_report",
        labs=[Lab("Hemoglobin", "13.5", "g/dL", "13 - 17", None, 1), Lab("WBC", "6.1", "x10^9/L", "4 - 11", None, 1)],
        medications=[Medication("Amoxicillin", "500 mg", "oral", "1+1+1", "7 days", None, 1)],
    )


def test_clean_result_has_no_reasons():
    assert review_reasons(clean(), mock_provider=False) == []


def test_mock_provider():
    assert review_reasons(clean(), mock_provider=True) == ["mock_provider"]


@pytest.mark.parametrize("mutate,reason", [
    (lambda r: setattr(r, "routes", [PageRoute(1, "vision", "reversed_arabic_words")]),
     "text_layer_garbled_fallback_to_vision"),
    (lambda r: r.labs.append(Lab(None, "5.0", "mg/L", None, None, 1)), "lab_value_without_test_name"),
    (lambda r: r.labs.append(Lab("CRP", "  ", "mg/L", None, None, 1)), "lab_test_name_without_value"),
    (lambda r: r.labs.append(Lab("CRP", "N/A", "mg/L", None, None, 1)), "lab_test_name_without_value"),
    (lambda r: r.labs.append(Lab("hemoglobin", "12.1", "g/dl", None, None, 2)), "duplicate_test_conflicting_values"),
    (lambda r: r.medications.append(Medication("Ventolin", None, "inhaled", "2 puffs prn", None, None, 1)),
     "medication_missing_dosage_or_frequency"),
    (lambda r: r.medications.append(Medication("Ventolin", "100 mcg", None, "—", None, None, 1)),
     "medication_missing_dosage_or_frequency"),
    (lambda r: setattr(r, "handwriting_present", True), "handwriting_present"),
    (lambda r: r.calls.append(CallStats("vision", [1], "m", retried=True)), "model_output_retried"),
    (lambda r: setattr(r, "document_type", "other"), "document_type_other"),
    (lambda r: (r.labs.clear(), r.medications.clear()), "no_items_extracted"),
])
def test_each_trigger(mutate, reason):
    r = clean()
    mutate(r)
    assert review_reasons(r, mock_provider=False) == [reason]


def test_not_triggered_by_digit_script_or_other_unit():
    r = clean()
    r.labs.append(Lab("Hemoglobin", "١٣٫٥", "g/dL", None, None, 2))  # same value, Arabic-Indic digits
    r.labs.append(Lab("Hemoglobin", "8.4", "mmol/L", None, None, 2))  # same test, other unit printed too
    r.routes.append(PageRoute(2, "vision", "no_text_layer"))  # plain scan, not a garbled layer
    assert review_reasons(r, mock_provider=False) == []


def test_engine_reasons_are_kept_and_unique():
    r = clean()
    r.review_reasons = ["item_page_outside_call"]
    r.handwriting_present = True
    assert review_reasons(r, mock_provider=True) == ["item_page_outside_call", "mock_provider", "handwriting_present"]
