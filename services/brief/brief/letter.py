"""Records request letter: the patient asks a hospital or clinic for a copy of their records (Arabic / English).

Code only, no model. The legal basis depends on the deployment's region (REGION): in Saudi Arabia and the UAE the
patient's right of access under the data protection law and their rights as a patient, without article numbers; in
the US the HIPAA Privacy Rule right of access. The wording is a DRAFT until each country's lawyer approves it, and
the response says so (notice). Nothing is stored; the letter holds the
patient's name and ID only because the hospital needs them to find the file. Never logged.
"""

from __future__ import annotations

import io
import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, SimpleDocTemplate, Spacer

from brief.labels import fmt_date
from brief.pdf import MARGIN, PAGE, BText, register_fonts
from medrec.region import DEFAULT_REGION

RecordKind = Literal["full_record", "lab_results", "radiology_reports", "discharge_summaries", "prescriptions",
                     "visit_notes", "vaccinations"]
RECORDS: dict[str, tuple[str, str]] = {
    "full_record": ("My complete medical record", "ملفي الطبي كاملًا"),
    "lab_results": ("Laboratory results", "نتائج التحاليل المخبرية"),
    "radiology_reports": ("Radiology reports", "تقارير الأشعة"),
    "discharge_summaries": ("Discharge summaries", "ملخصات الخروج من المستشفى"),
    "prescriptions": ("Prescriptions", "الوصفات الطبية"),
    "visit_notes": ("Clinic visit reports", "تقارير الزيارات والعيادات"),
    "vaccinations": ("Vaccination record", "سجل التطعيمات"),
}
# Per region: ID label, legal basis, greeting and closing (English), page size. AE keeps the Gulf wording, which
# names no country; the US cites the HIPAA right of access (45 CFR 164.524: a reply within 30 days of receipt).
_GULF_BASIS = {
    "en": ("I make this request under the Personal Data Protection Law, which gives me the right to access my "
           "personal data and to obtain a copy of it, and under my rights as a patient to obtain my medical reports."),
    "ar": ("أتقدم بهذا الطلب استنادًا إلى نظام حماية البيانات الشخصية الذي يكفل لي حق الوصول إلى بياناتي "
           "الشخصية والحصول على نسخة منها، وإلى حقوقي كمريض في الحصول على تقاريري الطبية."),
}
REGION_TEXT: dict[str, dict] = {
    "SA": {"id": ("ID / Iqama number", "رقم الهوية / الإقامة"), "basis": _GULF_BASIS,
           "dear": "Dear Sir or Madam,", "close": "Yours faithfully,", "page": PAGE},
    "AE": {"id": ("Emirates ID number", "رقم الهوية الإماراتية"), "basis": _GULF_BASIS,
           "dear": "Dear Sir or Madam,", "close": "Yours faithfully,", "page": PAGE},
    "US": {"id": ("ID number", "رقم الهوية"),
           "basis": {
               "en": ("I make this request under the right of access in the HIPAA Privacy Rule (45 CFR 164.524), "
                      "which gives me the right to obtain a copy of my health information, in the electronic form I "
                      "ask for if it is readily producible. The rule asks you to act on this request within 30 days "
                      "of receiving it."),
               "ar": ("أتقدم بهذا الطلب استنادًا إلى حق الوصول في قاعدة الخصوصية لقانون HIPAA (45 CFR 164.524)، "
                      "الذي يكفل لي حق الحصول على نسخة من معلوماتي الصحية بالصيغة الإلكترونية التي أطلبها إن أمكن "
                      "إعدادها بسهولة. وتطلب القاعدة منكم الرد على هذا الطلب خلال 30 يومًا من استلامه."),
           },
           "dear": "To whom it may concern,", "close": "Sincerely,", "page": LETTER},
}
NOTICE = ("Draft wording: the legal basis in this letter must be approved by the data-protection lawyer before it "
          "is offered to patients.")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class LetterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    language: Literal["ar", "en", "both"] = Field("both", description="both: an Arabic page, then an English page.")
    patient_name: str = Field(min_length=2, max_length=100)
    id_number: str | None = Field(None, max_length=20, pattern=r"^[0-9٠-٩A-Za-z\- ]+$",
                                  description="National ID, Iqama or passport number.")
    date_of_birth: date | None = None
    file_number: str | None = Field(None, max_length=30, description="The hospital's file (MRN) number, if known.")
    facility: str = Field(min_length=2, max_length=150, description="Hospital or clinic name.")
    records: list[RecordKind] = Field(default_factory=lambda: ["full_record"], min_length=1, max_length=7)
    period_from: date | None = None
    period_to: date | None = None
    send_to_email: str | None = Field(None, max_length=254, description="Where the hospital should send the copy.")
    phone: str | None = Field(None, max_length=20, pattern=r"^[0-9٠-٩+\- ]+$")
    as_of: date | None = Field(None, description="Date on the letter (default: today).")

    @field_validator("send_to_email")
    @classmethod
    def _email(cls, v: str | None) -> str | None:
        if v is not None and not _EMAIL.match(v.strip()):
            raise ValueError("not an e-mail address")
        return v.strip() if v else v

    @field_validator("patient_name", "facility", "file_number")
    @classmethod
    def _one_line(cls, v: str | None) -> str | None:
        return " ".join(v.split()) if v else v


class LetterResponse(BaseModel):
    status: Literal["ok"] = "ok"
    request_id: str
    notice: str = NOTICE
    text_en: str | None
    text_ar: str | None
    pdf_base64: str
    pages: int


def _period(r: LetterRequest, lang: str) -> str:
    f, t = fmt_date(r.period_from.isoformat(), lang) if r.period_from else None, \
        fmt_date(r.period_to.isoformat(), lang) if r.period_to else None
    if lang == "ar":
        if f and t:
            return f" عن الفترة من {f} إلى {t}"
        return f" منذ {f}" if f else (f" حتى {t}" if t else "")
    if f and t:
        return f" for the period {f} to {t}"
    return f" from {f} onwards" if f else (f" up to {t}" if t else "")


def text(r: LetterRequest, lang: Literal["ar", "en"], today: date, region: str = DEFAULT_REGION) -> str:
    """The letter as plain text, paragraphs separated by blank lines."""
    i = 1 if lang == "ar" else 0
    rt = REGION_TEXT.get(region, REGION_TEXT[DEFAULT_REGION])
    items = [RECORDS[k][i] for k in dict.fromkeys(r.records)]
    dob = fmt_date(r.date_of_birth.isoformat(), lang) if r.date_of_birth else None
    when = fmt_date(today.isoformat(), lang)
    if lang == "ar":
        who = [f"أنا {r.patient_name}"] + ([f"{rt['id'][1]}: {r.id_number}"] if r.id_number else []) + \
              ([f"تاريخ الميلاد: {dob}"] if dob else []) + ([f"رقم الملف الطبي: {r.file_number}"] if r.file_number else [])
        parts = [
            f"التاريخ: {when}",
            f"إلى: إدارة السجلات الطبية، {r.facility}",
            "الموضوع: طلب نسخة من سجلاتي الطبية",
            "السلام عليكم ورحمة الله وبركاته،",
            "، ".join(who) + f"، أطلب نسخة من السجلات الطبية التالية المحفوظة لديكم{_period(r, 'ar')}:\n"
            + "\n".join(f"- {x}" for x in items),
            rt["basis"]["ar"],
        ]
        send = []
        if r.send_to_email:
            send.append(f"أرجو إرسال السجلات بصيغة إلكترونية (PDF) إلى البريد الإلكتروني: {r.send_to_email}")
        else:
            send.append("أرجو تزويدي بالسجلات بصيغة إلكترونية (PDF) إن أمكن.")
        if r.phone:
            send.append(f"للتواصل: {r.phone}")
        send.append("وإذا احتجتم إلى أي مستند لإثبات هويتي فأرجو التواصل معي.")
        parts += ["\n".join(send), "وتفضلوا بقبول فائق الاحترام،",
                  f"الاسم: {r.patient_name}\nالتوقيع: ____________________"]
        return "\n\n".join(parts)
    who = [f"I, {r.patient_name}"] + ([f"{rt['id'][0]} {r.id_number}"] if r.id_number else []) + \
          ([f"date of birth {dob}"] if dob else []) + ([f"file number {r.file_number}"] if r.file_number else [])
    parts = [
        f"Date: {when}",
        f"To: Medical Records Department, {r.facility}",
        "Subject: Request for a copy of my medical records",
        rt["dear"],
        ", ".join(who) + f", request a copy of the following medical records that you hold{_period(r, 'en')}:\n"
        + "\n".join(f"- {x}" for x in items),
        rt["basis"]["en"],
    ]
    send = [f"Please send the records in electronic form (PDF) to: {r.send_to_email}" if r.send_to_email
            else "Please provide the records in electronic form (PDF) if possible."]
    if r.phone:
        send.append(f"Phone: {r.phone}")
    send.append("If you need any document to confirm my identity, please contact me.")
    parts += ["\n".join(send), rt["close"], f"Name: {r.patient_name}\nSignature: ____________________"]
    return "\n\n".join(parts)


def render(r: LetterRequest, today: date, font_regular: str = "", font_bold: str = "",
           region: str = DEFAULT_REGION) -> tuple[bytes, int, dict]:
    """PDF (A4, or US Letter in the US; one page per language), its page count, and the texts by language."""
    register_fonts(font_regular, font_bold)
    langs = ["ar", "en"] if r.language == "both" else [r.language]
    texts = {lg: text(r, lg, today, region) for lg in langs}  # type: ignore[arg-type]
    story: list = []
    for n, lg in enumerate(langs):
        if n:
            story.append(PageBreak())
        align = "right" if lg == "ar" else "left"
        paras = texts[lg].split("\n\n")
        for k, para in enumerate(paras):
            bold = k == 2  # the subject line
            story += [BText(para, 11, bold, align, leading=16), Spacer(0, 9 if k < 3 else 11)]
    buf = io.BytesIO()
    pages = {"n": 0}

    def count(_c, _d):
        pages["n"] += 1

    SimpleDocTemplate(buf, pagesize=REGION_TEXT.get(region, REGION_TEXT[DEFAULT_REGION])["page"], leftMargin=MARGIN + 6 * mm, rightMargin=MARGIN + 6 * mm,
                      topMargin=22 * mm, bottomMargin=20 * mm, title="Records request", author="Patient",
                      creator="Medical Records AI", invariant=1).build(story, onFirstPage=count, onLaterPages=count)
    return buf.getvalue(), pages["n"], texts
