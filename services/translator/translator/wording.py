"""Fixed patient-facing sentences, written by code (not AI), in Arabic and English.

These sentences state only what the code computed. Never "normal"/"abnormal": the report's own
printed range is the reference, and only a doctor can say what a result means for the patient.
"""

from __future__ import annotations

POSITION = {
    "en": {
        "below_range": "Your result is below the reference range printed on your report.",
        "within_range": "Your result is within the reference range printed on your report.",
        "above_range": "Your result is above the reference range printed on your report.",
    },
    "ar": {
        "below_range": "نتيجتك أقل من المعدل المرجعي المطبوع في تقريرك.",
        "within_range": "نتيجتك ضمن المعدل المرجعي المطبوع في تقريرك.",
        "above_range": "نتيجتك أعلى من المعدل المرجعي المطبوع في تقريرك.",
    },
}

NOT_COMPARED = {
    "en": {
        "no_range": "No reference range is printed for this test, so we did not compare your result.",
        "range_depends_on_group": "The reference range printed for this test depends on sex or age, so we did not "
                                  "compare your result. Your doctor can tell you which range applies to you.",
        "range_not_understood": "We could not read the reference range reliably, so we did not compare your result.",
        "result_not_numeric": "This result is written in words, so we did not compare it with a range.",
        "result_not_understood": "We could not read this result reliably. Please check it on the original report.",
        "result_needs_checking": "This result looks unusual for this test and may have been read incorrectly. "
                                 "Please check it on the original report.",
        "result_on_range_edge": "This result is written as a limit (for example \"less than\"), so we cannot "
                                "tell whether it is inside the reference range.",
    },
    "ar": {
        "no_range": "لا يوجد معدل مرجعي مطبوع لهذا التحليل، لذلك لم نقارن نتيجتك.",
        "range_depends_on_group": "المعدل المرجعي المطبوع لهذا التحليل يختلف حسب الجنس أو العمر، لذلك لم نقارن "
                                  "نتيجتك. يمكن لطبيبك أن يوضح لك المعدل المناسب لك.",
        "range_not_understood": "لم نتمكن من قراءة المعدل المرجعي بدقة، لذلك لم نقارن نتيجتك.",
        "result_not_numeric": "هذه النتيجة مكتوبة بالكلمات، لذلك لم نقارنها بمعدل.",
        "result_not_understood": "لم نتمكن من قراءة هذه النتيجة بدقة. يرجى مراجعتها في التقرير الأصلي.",
        "result_needs_checking": "تبدو هذه النتيجة غير معتادة لهذا التحليل وربما قُرئت بشكل خاطئ. "
                                 "يرجى مراجعتها في التقرير الأصلي.",
        "result_on_range_edge": "هذه النتيجة مكتوبة كحدّ (مثل \"أقل من\")، لذلك لا يمكننا معرفة إن كانت "
                                "ضمن المعدل المرجعي.",
    },
}

FLAG_DISAGREES = {
    "en": "The mark printed next to this result on your report does not match our comparison. "
          "Please check the original report.",
    "ar": "العلامة المطبوعة بجانب هذه النتيجة في تقريرك لا تطابق مقارنتنا. يرجى مراجعة التقرير الأصلي.",
}

DISCLAIMER = {
    "en": "This explanation was written with the help of AI to make your report easier to read. It is not a "
          "diagnosis or medical advice. Do not start, stop or change any treatment based on it. "
          "Discuss your results with your doctor.",
    "ar": "كُتب هذا الشرح بمساعدة الذكاء الاصطناعي لتسهيل قراءة تقريرك. وهو ليس تشخيصاً ولا نصيحة طبية. "
          "لا تبدأ أي علاج أو توقفه أو تغيّره بناءً عليه. ناقش نتائجك مع طبيبك.",
}

UNREVIEWED = {
    "en": "Some parts of this report may have been read incorrectly. Please compare with the original report.",
    "ar": "ربما قُرئت بعض أجزاء هذا التقرير بشكل غير صحيح. يرجى المقارنة مع التقرير الأصلي.",
}


def overview_text(lang: str, total: int, above: int, below: int, within: int, not_compared: int) -> str:
    if total == 0:
        return ("This report has no lab results to compare." if lang == "en"
                else "لا يحتوي هذا التقرير على نتائج تحاليل للمقارنة.")
    if lang == "en":
        parts = [f"{total} result{'s' if total != 1 else ''} on this report."]
        if within:
            parts.append(f"{within} within the printed reference range.")
        if above:
            parts.append(f"{above} above it.")
        if below:
            parts.append(f"{below} below it.")
        if not_compared:
            parts.append(f"{not_compared} not compared.")
        return " ".join(parts)
    parts = [f"عدد النتائج في هذا التقرير: {total}."]
    if within:
        parts.append(f"ضمن المعدل المرجعي المطبوع: {within}.")
    if above:
        parts.append(f"أعلى منه: {above}.")
    if below:
        parts.append(f"أقل منه: {below}.")
    if not_compared:
        parts.append(f"لم تتم مقارنتها: {not_compared}.")
    return " ".join(parts)
