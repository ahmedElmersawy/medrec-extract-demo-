"""Records request letter: both languages, every requested record listed, nothing logged about the patient."""

from __future__ import annotations

import base64
import logging

import pytest
from brief_helpers import H, brief_client

URL = "/api/v1/ai/records-request-letter"
BODY = {"patient_name": "Test Person Alpha", "id_number": "1023456789", "date_of_birth": "1980-04-12",
        "file_number": "MRN-00123", "facility": "Synthetic Specialist Hospital",
        "records": ["lab_results", "radiology_reports"], "period_from": "2025-01-01", "period_to": "2026-12-01",
        "send_to_email": "records-intake@example.com", "phone": "0551234567", "as_of": "2026-12-13"}


def test_letter_in_both_languages():
    j = brief_client().post(URL, json=BODY, headers=H).json()
    assert j["status"] == "ok" and j["pages"] == 2 and "lawyer" in j["notice"]
    en, ar = j["text_en"], j["text_ar"]
    for x in ("Test Person Alpha", "1023456789", "MRN-00123", "Synthetic Specialist Hospital", "Laboratory results",
              "Radiology reports", "1 January 2025 to 1 December 2026", "records-intake@example.com",
              "Personal Data Protection Law", "13 December 2026"):
        assert x in en
    for x in ("Test Person Alpha", "نتائج التحاليل المخبرية", "تقارير الأشعة", "نظام حماية البيانات الشخصية",
              "1 يناير 2025", "records-intake@example.com"):
        assert x in ar
    assert "Discharge" not in en  # only what was asked for
    assert base64.b64decode(j["pdf_base64"]).startswith(b"%PDF")


def test_us_letter_cites_the_hipaa_right_of_access_on_us_letter_paper():
    j = brief_client(region="US").post(URL, json=BODY, headers=H).json()
    en, ar = j["text_en"], j["text_ar"]
    assert "45 CFR 164.524" in en and "30 days" in en and "To whom it may concern," in en and "Sincerely," in en
    assert "HIPAA" in ar and "30 يومًا" in ar
    assert "Personal Data Protection" not in en and "Iqama" not in en and "الإقامة" not in ar
    assert b"/MediaBox [ 0 0 612 792 ]" in base64.b64decode(j["pdf_base64"])  # US Letter, not A4


def test_uae_letter_keeps_the_gulf_basis_with_the_emirates_id():
    j = brief_client(region="AE").post(URL, json=BODY, headers=H).json()
    assert "Emirates ID number 1023456789" in j["text_en"] and "Personal Data Protection Law" in j["text_en"]
    assert "رقم الهوية الإماراتية" in j["text_ar"] and "HIPAA" not in j["text_en"]


@pytest.mark.parametrize("lang", ["ar", "en"])
def test_one_language_is_one_page(lang):
    j = brief_client().post(URL, json=BODY | {"language": lang}, headers=H).json()
    assert j["pages"] == 1 and (j["text_ar"] is None) == (lang == "en") and (j["text_en"] is None) == (lang == "ar")


def test_minimal_letter_and_pdf_format():
    r = brief_client().post(URL + "?format=pdf", json={"patient_name": "Test Person", "facility": "Clinic X"},
                            headers=H)
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.headers["cache-control"] == "no-store" and r.content.startswith(b"%PDF")


@pytest.mark.parametrize("bad", [{"send_to_email": "not-an-email"}, {"records": ["everything"]},
                                 {"records": []}, {"phone": "call me"}, {"patient_name": "x"}])
def test_bad_fields_are_rejected_without_echo(bad):
    r = brief_client().post(URL, json=BODY | bad, headers=H)
    assert r.status_code == 422 and "Test Person Alpha" not in r.text and "not-an-email" not in r.text


def test_needs_the_key():
    assert brief_client().post(URL, json=BODY).status_code == 401


def test_logs_hold_no_patient_data(caplog):
    with caplog.at_level(logging.INFO):
        brief_client().post(URL, json=BODY, headers=H)
    text = caplog.text
    assert "letter_built" in text
    for x in ("Test Person Alpha", "1023456789", "MRN-00123", "Synthetic Specialist", "example.com", "0551234567"):
        assert x not in text
