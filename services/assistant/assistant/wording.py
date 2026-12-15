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

URGENT = {
    "en": "This may need urgent care. If it is happening now, call 997 (ambulance) or 911, or go to the nearest "
          "emergency department. This app cannot help in an emergency.",
    "ar": "قد تحتاج هذه الحالة إلى رعاية عاجلة. إذا كانت تحدث الآن، فاتصل بالرقم 997 (الإسعاف) أو 911، أو توجّه "
          "إلى أقرب قسم طوارئ. لا يستطيع هذا التطبيق المساعدة في حالات الطوارئ.",
}

UNAVAILABLE = {
    "en": "I could not give a checked answer right now. Please look at your documents or try again later.",
    "ar": "لم أتمكن من تقديم إجابة موثّقة الآن. يُرجى الرجوع إلى مستنداتك أو المحاولة لاحقًا.",
}
