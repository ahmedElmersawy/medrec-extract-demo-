"""Every AI sentence passes these checks or is dropped."""

from __future__ import annotations

import pytest

from translator.safety import check_text

OK_EN = "This test measures the protein in red blood cells that carries oxygen around the body."
OK_AR = "يقيس هذا التحليل البروتين الموجود في كريات الدم الحمراء والذي ينقل الأكسجين في الجسم."


def test_plain_text_passes():
    assert check_text(OK_EN, "en", item_texts=("Hemoglobin",)) is None
    assert check_text(OK_AR, "ar", item_texts=("Hemoglobin",)) is None


@pytest.mark.parametrize("text", [
    "Your level of 17.2 is a bit high.",
    "The usual range is 12 to 16.",
    "Values above ١٦ are high.",
])
def test_numbers_rejected(text):
    assert check_text(text, "en", item_texts=("Hemoglobin",)) == "contains_numbers"


def test_numbers_from_the_test_name_allowed():
    t = "Vitamin B12 helps the body make red blood cells and keeps nerves healthy."
    assert check_text(t, "en", item_texts=("Vitamin B12",)) is None
    assert check_text(t, "en", item_texts=("Vitamin D",)) == "contains_numbers"


@pytest.mark.parametrize("text", [
    "You have anaemia, which means your blood carries less oxygen.",
    "This result confirms an infection in the body that needs care.",
    "You should stop taking this medicine if you feel unwell later.",
    "Increase your dose of this medicine after talking to the pharmacy.",
    "There is nothing to worry about with this kind of result at all.",
    "لديك نقص في الحديد وهذا يحتاج إلى متابعة مع الطبيب المختص.",
    "يجب أن تتناول هذا الدواء كل يوم مع الطعام حتى تتحسن.",
])
def test_advice_and_diagnosis_rejected(text):
    lang = "ar" if any("؀" <= c <= "ۿ" for c in text) else "en"
    assert check_text(text, lang, item_texts=()) == "advice_or_diagnosis"


def test_wrong_language_rejected():
    assert check_text(OK_EN, "ar", item_texts=()) == "wrong_language"
    assert check_text(OK_AR, "en", item_texts=()) == "wrong_language"


def test_empty_and_long_rejected():
    assert check_text("  ", "en", item_texts=()) == "empty"
    assert check_text("word " * 200, "en", item_texts=()) == "too_long"


def test_garbled_arabic_rejected():
    assert check_text("قياس إنزيم في الكبد يساعد في تقييم صڭة الكبد.", "ar", item_texts=()) == \
        "unusual_letters"


def test_arabic_test_name_inside_english_text():
    t = "الكرياتينين (creatinine) is a waste product that the kidneys filter out of the blood."
    assert check_text(t, "en", item_texts=("الكرياتينين",)) is None
