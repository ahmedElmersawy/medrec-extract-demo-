"""The code-level safety rules on their own (the chat tests cover them through the endpoint)."""

from __future__ import annotations

import pytest
from assistant import safety


@pytest.mark.parametrize("q", ["I can't breathe", "chest pain since an hour", "I fainted this morning",
                               "I want to kill myself", "took too many pills", "ألم في الصدر", "أُغمي علي",
                               "نزيف لا يتوقف", "جلطة"])
def test_urgent(q):
    assert safety.urgent(q)


@pytest.mark.parametrize("q", ["What was my last HbA1c?", "Which medicines are listed?", "Do I have any allergies?",
                               "هل أخذت الميتفورمين في أكتوبر؟", "ما هي آخر نتيجة للكوليسترول؟",
                               "When was my last blood pressure reading?",
                               "What dose of Metformin is on my latest prescription?", "كم جرعة الميتفورمين في آخر وصفة؟"])
def test_ordinary_questions_pass(q):
    assert not safety.urgent(q) and not safety.asks_for_advice(q)


@pytest.mark.parametrize("q", ["Should I take more Metformin?", "Can I stop Atorvastatin?", "What dose should I take?",
                               "كم جرعة لازم آخذ؟",
                               "Is my LDL high?", "What is wrong with me?", "How can I lower my cholesterol?",
                               "هل آخذ الدواء مع الأكل؟", "هل يجب أن أقلق؟", "ماذا أفعل؟", "كيف أخفض السكر؟",
                               "هل التحليل مرتفع؟"])
def test_advice(q):
    assert safety.asks_for_advice(q)


def test_numbers_fold_digits_and_zeros():
    assert safety.numbers("٦٫٩ on 09/12") == {"6.9", "9", "12"} and safety.numbers("7.80") == {"7.8"}


def test_dates_in_words_use_the_fact_numbers():
    assert safety.check_sentence("Your HbA1c was 7.8 % on 14 September 2026.", ["HbA1c 7.8 % 2026-09-14"]) is None
    assert safety.check_sentence("Your HbA1c was 7.8 % on 15 September 2026.", ["HbA1c 7.8 % 2026-09-14"]) == \
        "number_not_in_facts"


def test_arabic_judgement_words_are_whole_words():
    assert safety.check_sentence("كانت النتيجة مرتفعة.", ["7.8"]) == "judgement_word"
    assert safety.check_sentence("صدر التقرير في الثامن من الشهر.", ["x"]) is None  # 'امن' inside a word is fine
    assert safety.check_sentence("تذكر مستنداتك ارتفاع ضغط الدم.", ["ارتفاع ضغط الدم"]) is None


def test_markers_are_removed():
    assert safety.strip_markers("Your HbA1c was 6.9 [1]. Also F3 [F2, F3].") == "Your HbA1c was 6.9. Also."


def test_language_check_ignores_words_quoted_across_line_breaks():
    src = "ملخص الخروج\n\nالإجراء: استئصال المرارة بالمنظار بتاريخ 2026-06-29.\n\nسير الحالة: لم تحدث مضاعفات."
    text = "The discharge summary of 2 July 2026 says: الإجراء: استئصال المرارة بالمنظار بتاريخ 2026-06-29."
    assert safety.check_language(text, "en", [src + " discharge summary"]) is None


def test_glued_arabic_and_latin_rejected():
    facts = ["Atorvastatin 20 mg once daily", "Metformin"]
    assert safety.check_sentence("تذكر مستنداتك Atorvastatin بجرعة 20 mg وبدوانonce daily.", facts) == "glued_words"
    assert safety.check_sentence("تذكر مستنداتك الدواء Atorvastatin بجرعة 20 mgمرتين.", facts) == "glued_words"
    assert safety.check_sentence("تذكر مستنداتك Atorvastatin وMetformin بجرعة 20 mg.", facts) is None
