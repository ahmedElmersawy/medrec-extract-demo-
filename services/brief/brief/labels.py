"""Fixed wording of the brief in English and Arabic. Nothing here interprets a value."""

from __future__ import annotations

import re

L: dict[str, tuple[str, str]] = {
    "title": ("Visit brief", "ملخص الزيارة"),
    "prepared": ("Prepared by the patient from their own documents. Not a clinic record.",
                 "أعدّه المريض من مستنداته. ليس سجلًّا صادرًا عن عيادة."),
    "brief_date": ("Brief date", "تاريخ الملخص"),
    "period": ("Period covered", "الفترة"),
    "months": ("months", "شهرًا"),
    "name": ("Name", "الاسم"),
    "age": ("Age", "العمر"),
    "reason": ("Reason for this visit", "سبب الزيارة"),
    "symptoms": ("Symptoms", "الأعراض"),
    "questions": ("Questions for the doctor", "أسئلة للطبيب"),
    "translated": ("translated", "مترجم"),
    "translation_failed": ("translation not available", "الترجمة غير متاحة"),
    "tr_in_appendix": ("translation in the appendix", "الترجمة في الملحق"),
    "medicines": ("Medicines", "الأدوية"),
    "taking_now": ("Taking now (confirmed by the patient)", "يتناولها الآن (أكّدها المريض)"),
    "patient_added": ("added by the patient, not in any document", "أضافها المريض، غير موجودة في أي مستند"),
    "not_confirmed": ("Seen in documents, not confirmed", "وردت في المستندات، لم يؤكّدها المريض"),
    "allergies": ("Allergies (reported by the patient)", "الحساسية (حسب المريض)"),
    "conditions": ("Long-term conditions (reported by the patient)", "الأمراض المزمنة (حسب المريض)"),
    "recorded": ("Allergies and conditions in the documents (not confirmed by the patient)",
                 "الحساسية والأمراض في المستندات (لم يؤكّدها المريض)"),
    "all_recorded": ("All allergies and conditions in the documents", "جميع الحساسيات والأمراض في المستندات"),
    "more_recorded": ("More conditions in the appendix: {n}", "أمراض أخرى في الملحق: {n}"),
    "more_recorded_allergies": ("More allergies in the appendix: {n}", "حساسيات أخرى في الملحق: {n}"),
    "c_item": ("Item", "البند"),
    "c_kind": ("Kind", "النوع"),
    "c_details": ("Details as written", "التفاصيل كما كُتبت"),
    "c_status": ("Status as written", "الحالة كما كُتبت"),
    "k_allergy": ("Allergy", "حساسية"),
    "k_condition": ("Condition", "مرض"),
    "status_not_stated": ("not stated", "غير مذكورة"),
    "results": ("Recent results", "النتائج الحديثة"),
    "vitals": ("Vital signs", "العلامات الحيوية"),
    "visits": ("Earlier recorded visits", "زيارات سابقة مسجّلة"),
    "checks": ("Points to check", "نقاط للتحقق"),
    "appendix": ("Appendix", "الملحق"),
    "all_results": ("All results", "جميع النتائج"),
    "all_medicines": ("All medicines in the documents", "جميع الأدوية في المستندات"),
    "all_vitals": ("All vital sign readings", "جميع قراءات العلامات الحيوية"),
    "all_checks": ("All points to check", "جميع نقاط التحقق"),
    "patient_words": ("The patient's words with translation", "كلام المريض مع الترجمة"),
    "documents": ("Documents", "المستندات"),
    "c_test": ("Test", "الفحص"),
    "c_value": ("Latest", "آخر قيمة"),
    "c_result": ("Result", "النتيجة"),
    "c_unit": ("Unit", "الوحدة"),
    "c_date": ("Date", "التاريخ"),
    "c_flag": ("Printed flag", "العلامة المطبوعة"),
    "c_range": ("Range as printed", "المدى كما طُبع"),
    "c_previous": ("Previous", "السابقة"),
    "c_change": ("Change", "الفرق"),
    "c_src": ("Doc", "مستند"),
    "c_medicine": ("Medicine", "الدواء"),
    "c_dose": ("Dose", "الجرعة"),
    "c_freq": ("How often", "عدد المرات"),
    "c_route": ("Route", "طريقة الأخذ"),
    "c_last_seen": ("Last seen", "آخر ظهور"),
    "c_vital": ("Vital sign", "العلامة"),
    "c_type": ("Type", "النوع"),
    "c_from": ("Clinic or lab", "الجهة"),
    "c_same_as": ("Same as", "مطابق لـ"),
    "v_assessment": ("Doctor's assessment, as said", "تقييم الطبيب كما قيل"),
    "v_started": ("Started", "بدأ"),
    "v_changed": ("Changed", "تغيّر"),
    "v_stopped": ("Stopped", "أوقف"),
    "v_tests": ("Tests ordered", "فحوص مطلوبة"),
    "in_days": ("in {d} days", "خلال {d} يومًا"),
    "more_tests": ("More tests in the appendix: {n}", "فحوص أخرى في الملحق: {n}"),
    "more_meds": ("More medicines in the appendix: {n}", "أدوية أخرى في الملحق: {n}"),
    "more_checks": ("More points in the appendix: {n}", "نقاط أخرى في الملحق: {n}"),
    "visits_page2": ("Earlier recorded visits: see page 2", "الزيارات السابقة: انظر الصفحة 2"),
    "undated": ("no date", "بدون تاريخ"),
    "footer": (("Organised from the patient's documents. Values copied as printed; not compared with reference "
                "ranges. Not medical advice."),
               "منظَّم من مستندات المريض. القيم منقولة كما طُبعت ولم تُقارن بالمعدلات المرجعية. ليس نصيحة طبية."),
    "page": ("Page {p} of {n}", "صفحة {p} من {n}"),
    "none_given": ("Not given", "لم تُذكر"),
    # one-page brief (D139): nothing is printed after page 1, so "in the appendix" becomes "not on this page"
    "more_tests_one": ("More results in this period, not on this page: {n}", "نتائج أخرى في هذه الفترة غير معروضة هنا: {n}"),
    "more_meds_one": ("More medicines, not on this page: {n}", "أدوية أخرى غير معروضة هنا: {n}"),
    "more_checks_one": ("More points, not on this page: {n}", "نقاط أخرى غير معروضة هنا: {n}"),
    "more_recorded_one": ("More conditions, not on this page: {n}", "أمراض أخرى غير معروضة هنا: {n}"),
    "more_recorded_allergies_one": ("More allergies, not on this page: {n}", "حساسيات أخرى غير معروضة هنا: {n}"),
    "tr_in_appendix_one": ("translation not shown: no room on the page", "الترجمة غير معروضة: لا مساحة في الصفحة"),
    "sources": ("Documents", "المستندات"),
    "suggested": ("Suggested questions (not yet approved by the patient)", "أسئلة مقترحة (لم يعتمدها المريض بعد)"),
    "suggested_ok": ("More questions (suggested by the app, chosen by the patient)",
                     "أسئلة أخرى (اقترحها التطبيق واختارها المريض)"),
    "suggested_note": ("Suggested by the app from the facts on this page; not medical advice.",
                       "اقترحها التطبيق من المعلومات في هذه الصفحة؛ ليست نصيحة طبية."),
    "more_suggested": ("More questions, not on this page: {n}", "أسئلة أخرى غير معروضة هنا: {n}"),
    "preview": ("PREVIEW: the suggested questions are not approved by the patient yet. Do not share this copy.",
                "معاينة: لم يعتمد المريض الأسئلة المقترحة بعد. لا تُشارَك هذه النسخة."),
}

# FHIR status codes as the source wrote them -> fixed wording (a translation of the code, not a judgement).
STATUS: dict[str, tuple[str, str]] = {
    "active": ("active", "نشطة"), "inactive": ("inactive", "غير نشطة"), "resolved": ("resolved", "زالت"),
    "remission": ("in remission", "في هدأة"), "recurrence": ("came back", "عادت"), "relapse": ("relapse", "انتكاس"),
    "unconfirmed": ("unconfirmed", "غير مؤكّدة"), "provisional": ("provisional", "مبدئية"),
    "differential": ("possible", "محتملة"), "confirmed": ("confirmed", "مؤكّدة"), "presumed": ("presumed", "مفترضة"),
}

# How the patient's copy arrived (Layer 1 document source).
CHANNELS: dict[str, tuple[str, str]] = {
    "upload": ("via upload", "رفع ملف"),
    "camera": ("via camera", "تصوير بالكاميرا"),
    "share": ("shared from an app", "مشاركة من تطبيق"),
    "whatsapp": ("via WhatsApp", "عبر واتساب"),
    "email": ("via e-mail", "عبر البريد الإلكتروني"),
    "fhir": ("FHIR file", "ملف FHIR"),
    "apple_health": ("Apple Health", "Apple Health"),
    "health_link": ("health link (QR)", "رابط صحي (QR)"),
}

DOC_TYPES: dict[str, tuple[str, str]] = {
    "laboratory_report": ("Lab report", "تقرير مختبر"),
    "prescription": ("Prescription", "وصفة طبية"),
    "radiology_report": ("Radiology report", "تقرير أشعة"),
    "discharge_summary": ("Discharge summary", "ملخص خروج"),
    "other": ("Other", "أخرى"),
}

# Points to check: built from the record's facts, plain statements only.
CHECKS: dict[str, tuple[str, str]] = {
    "conflicting_values": ("Two different values for {test} on {date}: both are shown.",
                           "قيمتان مختلفتان لـ {test} بتاريخ {date}: كلتاهما معروضة."),
    "undated_results": ("Results with no date: {n}. They are listed last in the appendix.",
                        "نتائج بدون تاريخ: {n}. مدرجة في آخر الملحق."),
    "same_test_in_different_units": ("{test} was reported in more than one unit; each unit has its own row.",
                                     "ورد {test} بأكثر من وحدة؛ لكل وحدة صف مستقل."),
    "duplicate_documents": ("Documents sent twice: {n}. Each is counted once.",
                            "مستندات أُرسلت مرتين: {n}. احتُسب كل منها مرة واحدة."),
    "source_needs_review": ("Documents that were hard to read: {n}. Check their values against the original.",
                            "مستندات صعبة القراءة: {n}. يُرجى مطابقة قيمها مع الأصل."),
    "results_without_test_name": ("Some results had no test name and are left out.",
                                  "بعض النتائج بلا اسم فحص ولذلك لم تُعرض."),
    "unconfirmed_medicines": ("Medicines seen in documents but not confirmed by the patient: {n}.",
                              "أدوية وردت في المستندات ولم يؤكّدها المريض: {n}."),
}

MONTHS_EN = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
             "November", "December"]
MONTHS_AR = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر",
             "ديسمبر"]

_ISO = re.compile(r"^(\d{4})-(\d{2})(?:-(\d{2}))?")


def fmt_date(s: str | None, lang: str) -> str | None:
    """'2026-05-03' -> '3 May 2026' / '3 مايو 2026'. Gregorian only; anything else is shown as given."""
    if not s:
        return None
    m = _ISO.match(s)
    if not m:
        return s
    y, mo, d = int(m.group(1)), int(m.group(2)), m.group(3)
    if not 1 <= mo <= 12:
        return s
    month = (MONTHS_AR if lang == "ar" else MONTHS_EN)[mo - 1]
    return f"{int(d)} {month} {y}" if d else f"{month} {y}"


_AR = re.compile(r"[؀-ۿݐ-ݿﭐ-﷿ﹰ-﻿]")


def is_arabic(text: str | None) -> bool:
    """More Arabic letters than Latin letters."""
    if not text:
        return False
    ar = len(_AR.findall(text))
    lat = len(re.findall(r"[A-Za-z]", text))
    return ar > 0 and ar >= lat


def t(key: str, lang: str, **kw: object) -> str:
    en, ar = L[key]
    return (ar if lang == "ar" else en).format(**kw)
