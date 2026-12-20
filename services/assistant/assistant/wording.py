"""Fixed sentences written by code, in Arabic and English. The doctors review this wording before launch."""

from __future__ import annotations

DISCLAIMER = {
    "en": "This answer is based only on your uploaded medical records and does not replace professional medical "
          "advice.",
    "ar": "تعتمد هذه الإجابة فقط على سجلاتك الطبية التي رفعتها، ولا تغني عن استشارة الطبيب.",
}

NOT_IN_RECORD = {
    "en": "I could not find this in your documents. If you have a document about it, you can add it.",
    "ar": "لم أجد هذه المعلومة في مستنداتك. إذا كان عندك مستند عنها، يمكنك إضافته.",
}

OTHER_PERSON = {
    "en": "I can only answer about the documents in your own record. Each person needs their own record.",
    "ar": "أستطيع الإجابة فقط عن المستندات الموجودة في سجلك أنت. لكل شخص سجله الخاص.",
}

REFUSED = {
    "en": "I can tell you what your documents say, but I cannot diagnose, judge your results or advise on "
          "treatment or doses. Please ask your doctor.",
    "ar": "أستطيع أن أخبرك بما تقوله مستنداتك، لكن لا أستطيع التشخيص أو الحكم على نتائجك أو تقديم نصائح عن "
          "العلاج أو الجرعات. يُرجى سؤال طبيبك.",
}

# The urgent-care message names the emergency numbers of the deployment's region (REGION, medrec/region.py).
URGENT_BY_REGION = {
    "SA": {
        "en": "This may need urgent care. If it is happening now, call 997 (ambulance) or 911, or go to the nearest "
              "emergency department. This app cannot help in an emergency.",
        "ar": "قد تحتاج هذه الحالة إلى رعاية عاجلة. إذا كانت تحدث الآن، فاتصل بالرقم 997 (الإسعاف) أو 911، أو "
              "توجّه إلى أقرب قسم طوارئ. لا يستطيع هذا التطبيق المساعدة في حالات الطوارئ.",
    },
    "AE": {
        "en": "This may need urgent care. If it is happening now, call 998 (ambulance) or 999, or go to the nearest "
              "emergency department. This app cannot help in an emergency.",
        "ar": "قد تحتاج هذه الحالة إلى رعاية عاجلة. إذا كانت تحدث الآن، فاتصل بالرقم 998 (الإسعاف) أو 999، أو "
              "توجّه إلى أقرب قسم طوارئ. لا يستطيع هذا التطبيق المساعدة في حالات الطوارئ.",
    },
    "US": {
        "en": "This may need urgent care. If it is happening now, call 911 or go to the nearest emergency room. "
              "This app cannot help in an emergency.",
        "ar": "قد تحتاج هذه الحالة إلى رعاية عاجلة. إذا كانت تحدث الآن، فاتصل بالرقم 911 أو توجّه إلى أقرب قسم "
              "طوارئ. لا يستطيع هذا التطبيق المساعدة في حالات الطوارئ.",
    },
}
URGENT = URGENT_BY_REGION["SA"]

# Words about suicide or self-harm: in the US the message starts with the 988 crisis line (call or text, all day).
# The Gulf regions keep the urgent-care message until the doctors confirm a national crisis line to name.
SELF_HARM_BY_REGION = {
    "US": {
        "en": "If you are thinking about suicide or hurting yourself, call or text 988 to reach the 988 Suicide & "
              "Crisis Lifeline, any time. If you are in danger now, call 911. This app cannot help in an "
              "emergency.",
        "ar": "إذا كنت تفكر في الانتحار أو في إيذاء نفسك، فاتصل أو أرسل رسالة نصية إلى الرقم 988 للوصول إلى خط "
              "988 للمساعدة في الأزمات، في أي وقت. إذا كنت في خطر الآن، فاتصل بالرقم 911. لا يستطيع هذا التطبيق "
              "المساعدة في حالات الطوارئ.",
    },
}


def urgent(region: str, language: str, *, self_harm: bool = False) -> str:
    """The fixed urgent-care message for the region (an unknown region gets the Saudi wording, the default)."""
    if self_harm and region in SELF_HARM_BY_REGION:
        return SELF_HARM_BY_REGION[region][language]
    return URGENT_BY_REGION.get(region, URGENT)[language]


# ---------- small talk and admin (assistant/intents.py): fixed replies, no model ----------

EXAMPLES = {
    "en": "For example: \"Give me a summary of my record\", \"What was my last HbA1c?\", \"Show my LDL as a graph\", "
          "\"What medicines am I on?\", \"What did my chest X-ray show?\"",
    "ar": "مثلًا: \"أعطني ملخص سجلي\"، \"ما آخر نتيجة للسكر التراكمي؟\"، \"اعرض الكوليسترول الضار في رسم بياني\"، "
          "\"ما الأدوية المذكورة في مستنداتي؟\"، \"ماذا أظهرت أشعة الصدر؟\"",
}

SMALL_TALK = {
    "greeting": {
        "en": "Hello! I can answer questions about the medical documents in your record, with the source of each "
              "answer.",
        "ar": "أهلًا بك! أستطيع الإجابة عن أسئلتك حول المستندات الطبية في سجلك، مع ذكر مصدر كل إجابة.",
    },
    "thanks": {
        "en": "You're welcome. Ask me anything else about your documents.",
        "ar": "على الرحب والسعة. اسألني أي شيء آخر عن مستنداتك.",
    },
    "goodbye": {
        "en": "Goodbye. Your documents stay in your record whenever you need them.",
        "ar": "مع السلامة. مستنداتك تبقى في سجلك متى احتجتها.",
    },
    "capabilities": {
        "en": "I read the medical documents in your record and answer from them: a summary of your record, your "
              "test results and how they changed (also as a graph), your medicines and doses as written, "
              "allergies, conditions, and what your reports and letters say. Each answer shows its source. I "
              "cannot diagnose, judge your results or advise on treatment: for that, ask your doctor.",
        "ar": "أقرأ المستندات الطبية في سجلك وأجيب منها: ملخص سجلك، نتائج تحاليلك وكيف تغيرت (وأيضًا في رسم "
              "بياني)، أدويتك وجرعاتها كما كُتبت، الحساسية، الحالات المرضية، وما تقوله تقاريرك ورسائل أطبائك. "
              "تُظهر كل إجابة مصدرها. لا أستطيع التشخيص أو الحكم على نتائجك أو تقديم نصائح عن العلاج: لذلك "
              "اسأل طبيبك.",
    },
}

ADMIN = {
    "en": "I cannot book appointments, renew prescriptions or contact your doctor. Please contact your clinic or "
          "pharmacy for that. I can answer questions about your documents.",
    "ar": "لا أستطيع حجز المواعيد أو تجديد الوصفات أو التواصل مع طبيبك. يُرجى التواصل مع عيادتك أو صيدليتك لذلك. "
          "أستطيع الإجابة عن أسئلتك حول مستنداتك.",
}

# ---------- questions that need a doctor (answer_type needs_doctor) ----------

NEEDS_DOCTOR = {
    "interpret": {
        "en": "Only your doctor can say what this means for you, because it depends on your whole health. You "
              "could ask about it at your next visit.",
        "ar": "طبيبك وحده يستطيع أن يقول ماذا يعني هذا بالنسبة لك، لأن ذلك يعتمد على حالتك الصحية كاملة. يمكنك "
              "أن تسأله عنه في زيارتك القادمة.",
    },
    "treatment": {
        "en": "Starting, stopping or changing a medicine or its dose, and choosing a treatment, need your doctor. "
              "Please do not change a medicine without asking them.",
        "ar": "بدء دواء أو إيقافه أو تغيير جرعته، واختيار العلاج، تحتاج إلى طبيبك. يُرجى عدم تغيير أي دواء دون "
              "سؤاله.",
    },
    "diagnosis": {
        "en": "Only a doctor can diagnose. I can tell you which conditions your documents list and what your "
              "reports say.",
        "ar": "التشخيص لا يكون إلا من الطبيب. أستطيع أن أخبرك بالحالات المذكورة في مستنداتك وبما تقوله تقاريرك.",
    },
    "side_effects": {
        "en": "Side effects and whether medicines can be taken together are questions for your doctor or "
              "pharmacist.",
        "ar": "الآثار الجانبية وإمكانية أخذ الأدوية معًا أسئلة لطبيبك أو للصيدلي.",
    },
}

WHAT_DOCUMENTS_SAY = {"en": "What your documents say:", "ar": "ما تقوله مستنداتك:"}

# ---------- images and charts ----------

IMAGES_NOTE = {
    "en": "Open a document to see its pages. I can explain what the written report says (for example \"What did "
          "my chest X-ray show?\"), but I cannot look at the images themselves.",
    "ar": "افتح المستند لترى صفحاته. أستطيع أن أشرح ما يقوله التقرير المكتوب (مثلًا \"ماذا أظهرت أشعة الصدر؟\")، "
          "لكن لا أستطيع قراءة الصور نفسها.",
}
IMAGING_LIST = {"en": "Your record has these imaging reports:", "ar": "يحتوي سجلك على تقارير الأشعة التالية:"}


def imaging_line(label: str, when: str | None, language: str) -> str:
    if language == "ar":
        return f"{label}" + (f"، بتاريخ {when}." if when else ".")
    return f"{label}" + (f", {when}." if when else ".")


def chart_intro(test: str, n: int, first: str | None, last: str | None, language: str) -> str:
    if language == "ar":
        s = f"نتائج {test} في مستنداتك ({n})"
        return s + (f"، من {first} إلى {last}:" if first and last and first != last else ":")
    s = f"Your {test} results in your documents ({n})"
    return s + (f", from {first} to {last}:" if first and last and first != last else ":")


def chart_point(value: str, when: str | None, flag: str | None, language: str) -> str:
    if language == "ar":
        return f"{value}" + (f" بتاريخ {when}" if when else "") + (f" (العلامة المطبوعة: {flag})" if flag else "") + "."
    return f"{value}" + (f" on {when}" if when else "") + (f" (printed flag: {flag})" if flag else "") + "."


CHART_ONE = {"en": "There is only one result, so there is no trend to draw yet.",
             "ar": "توجد نتيجة واحدة فقط، لذلك لا يوجد منحنى بعد."}
CHART_WHICH = {"en": "Which test should I draw? Your record has results for: {names}.",
               "ar": "أي تحليل تريد أن أرسمه؟ يحتوي سجلك على نتائج: {names}."}

UNAVAILABLE = {
    "en": "I could not give a checked answer right now. Please look at your documents or try again later.",
    "ar": "لم أتمكن من تقديم إجابة موثّقة الآن. يُرجى الرجوع إلى مستنداتك أو المحاولة لاحقًا.",
}

# ---------- record summary (POST /api/v1/ai/record-summary) ----------

SUMMARY_DISCLAIMER = {
    "en": "This summary is based only on your uploaded medical records and does not replace professional medical "
          "advice.",
    "ar": "يعتمد هذا الملخص فقط على سجلاتك الطبية التي رفعتها، ولا يغني عن استشارة الطبيب.",
}

SUMMARY_EMPTY = {
    "en": "Your record has no documents yet. Add a report, a prescription or a letter to see a summary here.",
    "ar": "لا يحتوي سجلك على مستندات بعد. أضف تقريرًا أو وصفة أو رسالة لترى ملخصًا هنا.",
}

SUMMARY_TITLES = {
    "overview": {"en": "Your record", "ar": "سجلك"},
    "allergies": {"en": "Allergies", "ar": "الحساسية"},
    "conditions": {"en": "Conditions", "ar": "الحالات المرضية"},
    "medicines": {"en": "Medicines in your documents", "ar": "الأدوية في مستنداتك"},
    "tests": {"en": "Latest test results", "ar": "أحدث نتائج التحاليل"},
    "vitals": {"en": "Latest measurements", "ar": "أحدث القياسات"},
}

MONTHS = {
    "en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"],
    "ar": ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر",
           "ديسمبر"],
}


def overview(language: str, n_documents: int, first: str | None, last: str | None) -> str:
    """The summary's first sentence, written by code from the document list (first and last: dates in words)."""
    if language == "ar":
        s = "يحتوي سجلك على " + ("مستند واحد" if n_documents == 1 else "مستندين" if n_documents == 2 else
                                   f"{n_documents} مستندات" if n_documents <= 10 else f"{n_documents} مستندًا")
        if first and last and first != last:
            return s + f"، من {first} إلى {last}."
        return s + (f"، بتاريخ {last}." if last else ".")
    s = f"Your record has {n_documents} document" + ("" if n_documents == 1 else "s")
    if first and last and first != last:
        return s + f", from {first} to {last}."
    return s + (f", dated {last}." if last else ".")


def norm_space(text: str) -> str:
    return " ".join(text.casefold().split())


def summary_sentence(f: dict, language: str, day) -> str:
    """One code-written sentence per fact: the summary without AI (no consent, model failed or rejected).
    day(iso) writes a date in words. Values are copied as printed; nothing is judged."""
    ar = language == "ar"

    def both(*parts: str | None) -> str:
        return " ".join(p for p in parts if p)

    k = f["kind"]
    if k == "allergy":
        r = f.get("reactions")
        if ar:
            return f"تذكر مستنداتك حساسية من {f['substance']}" + (f" (التفاعل: {r})." if r else ".")
        return f"Your documents list an allergy to {f['substance']}" + (f" (reaction: {r})." if r else ".")
    if k == "condition":
        return f"تذكر مستنداتك الحالة: {f['name']}." if ar else f"Your documents list {f['name']}."
    if k == "medicine":
        dose = f.get("dosage")
        how = both(None if dose and norm_space(dose) in norm_space(f["name"]) else dose, f.get("frequency"))
        last = day(f.get("last_listed"))
        if ar:
            return (f"الدواء {f['name']}" + (f"، {how}" if how else "") +
                    (f"، مذكور في مستند بتاريخ {last}." if last else "، مذكور في مستنداتك."))
        return (f"{f['name']}" + (f", {how}," if how else "") +
                (f" is listed in your document of {last}." if last else " is listed in your documents."))
    if k == "test_result":
        val, when = both(f.get("value"), f.get("unit")), day(f.get("date"))
        rng, flag = f.get("reference_range"), f.get("printed_flag")
        if ar:
            s = f"نتيجة {f['test']}: {val}" + (f" بتاريخ {when}" if when else "")
            s += (f" (المدى المطبوع في التقرير: {rng})" if rng else "") + "."
            return s + (f" وطبع التقرير العلامة {flag}." if flag else "")
        s = f"Your {f['test']} result was {val}" + (f" on {when}" if when else "")
        s += (f" (range printed on the report: {rng})" if rng else "") + "."
        return s + (f" The report printed the flag {flag}." if flag else "")
    if k == "test_change":
        a, b = day(f["from_date"]), day(f["to_date"])
        if ar:
            return f"كانت نتيجة {f['test']} {f['from_value']} بتاريخ {a}، ثم {f['to_value']} بتاريخ {b}."
        return f"Your {f['test']} was {f['from_value']} on {a} and {f['to_value']} on {b}."
    if k == "vital":
        val, when = both(f.get("value"), f.get("unit")), day(f.get("measured_at"))
        if ar:
            return f"قراءة {f['name']}: {val}" + (f" بتاريخ {when}." if when else ".")
        return f"Your {f['name']} was {val}" + (f" on {when}." if when else ".")
    return ""


UNCONFIRMED = {"en": "Medora couldn't confirm this value — open the document.",
               "ar": "لم يتمكن ميدورا من التأكد من هذه القيمة — افتح المستند."}


def result_line(test: str, value: str, unit: str | None, when: str | None, flag: str | None, language: str) -> str:
    """A result row as plain text (for reading aloud and copying), from the document's values."""
    v = " ".join(x for x in (value, unit) if x)
    if language == "ar":
        return f"{test}: {v}" + (f"، {when}" if when else "") + (f"، العلامة المطبوعة {flag}" if flag else "") + "."
    return f"{test}: {v}" + (f", {when}" if when else "") + (f", printed flag {flag}" if flag else "") + "."
