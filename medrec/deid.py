"""Removes personal identifiers from text before it is sent to an AI provider outside the country (PDPL).

What is replaced by a placeholder such as [P1]:
- the value after a personal-data label: name, file / MRN number, ID / Iqama / passport, date of birth,
  phone, address, e-mail, insurance or member number, and the doctor's name (English and Arabic labels);
- e-mail addresses and phone / ID numbers anywhere (9 or more digits in a row, or a phone number written
  with a country code or a Saudi mobile prefix);
- US identifiers anywhere (D135): Social Security numbers (123-45-6789), Medicare numbers (MBI, 1EG4-TE5-MK73),
  US phone numbers ((555) 123-4567, 555-123-4567, +1 555 123 4567), street addresses (123 Main St, Apt 4B),
  "City, ST 12345" and letter-plus-digit member numbers (XYZ123456789); and the value after US labels
  (SSN, Medicare / Medicaid ID, subscriber, group, account, guarantor, ZIP...);
- names the caller already knows (e.g. the patient's name in the brief), wherever they appear.

What is kept: test names, values, units, ranges, dates without a "birth" label, doses, the organisation's
name, ages. The job of the model needs these, and they do not identify the patient on their own.

Placeholders are numbered per text and can be put back (restore) when the model returns text that should
contain them (translation). restore fails closed: if any placeholder is missing, repeated or invented, it
returns None and the caller must not use the model's text.

Limits: works on text only. Document photos and audio still carry the identifiers; those need consent to
AI processing and transfer abroad (separate switches) and in-country hosting where available.
Self-contained on purpose (only the standard library), so any service can copy this one file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

_D = "0-9٠-٩۰-۹"  # Western, Arabic-Indic and Persian digits
_PH = re.compile(r"\[P(\d+)\]")

_LABELS_EN = [
    "patient full name", "patient's name", "patient name", "pt name", "pt. name", "full name", "name",
    "patient", "mrn", "m.r.n", "m.r.n.", "mr no", "mr no.", "mr#", "medical record no", "medical record no.",
    "medical record number", "file no", "file no.", "file number", "patient id", "pid", "id no", "id no.",
    "id number", "national id", "iqama", "iqama no", "iqama no.", "iqama number", "passport", "passport no",
    "passport no.", "dob", "d.o.b", "d.o.b.", "date of birth", "birth date", "mobile", "mobile no",
    "mobile no.", "phone", "phone no", "tel", "tel.", "telephone", "contact", "contact no", "address",
    "email", "e-mail", "referring doctor", "referring physician", "referred by", "ref. by", "ref by",
    "ref. dr", "ref dr", "doctor", "physician", "consultant", "requested by", "insurance no",
    "insurance no.", "policy no", "policy no.", "member id", "member no", "card no", "card no.",
    # US forms and statements
    "ssn", "ss#", "soc sec #", "social security", "social security no", "social security number",
    "medicare id", "medicare no", "medicare number", "medicare #", "mbi", "medicaid id", "medicaid no",
    "medicaid number", "member", "member name", "beneficiary", "beneficiary name", "member #", "member id #", "member number", "subscriber", "subscriber id",
    "subscriber name", "subscriber no", "insured", "insured name", "insured id", "policy holder", "policyholder",
    "policy number", "policy #", "group no", "group no.", "group number", "group #", "insurance id",
    "account", "account no", "account no.", "account number", "account #", "acct", "acct no", "acct #", "acct#",
    "guarantor", "mrn #", "mrn#", "id #", "id#", "patient id #", "pt", "pt.", "zip", "zip code", "fax",
    "home phone", "cell", "cell phone", "work phone", "emergency contact", "next of kin", "pcp",
    "primary care physician", "ordering physician", "ordering provider", "attending",
    "attending physician", "driver's license", "driver license",
]
_LABELS_AR = [
    "اسم المريض", "الاسم الكامل", "الاسم", "المريض", "رقم الملف", "الرقم الطبي", "رقم السجل الطبي",
    "رقم الهوية", "الهوية الوطنية", "الهوية", "السجل المدني", "رقم الإقامة", "رقم الاقامة", "الإقامة",
    "الاقامة", "رقم الجواز", "جواز السفر", "تاريخ الميلاد", "رقم الجوال", "الجوال", "رقم الهاتف", "الهاتف",
    "العنوان", "البريد الإلكتروني", "البريد الالكتروني", "الطبيب المعالج", "الطبيب المحول", "الطبيب",
    "رقم التأمين", "رقم البوليصة", "رقم العضوية",
]
_LABEL_ALT = "|".join(re.escape(x) for x in sorted(_LABELS_EN + _LABELS_AR, key=len, reverse=True))
# A label starts a line or follows a wide gap / table bar, so "Test Name:" or "Drug name:" never match "name:".
_FIELD = re.compile(
    rf"(?im)(?:^|(?<=\s\s)|(?<=[\t|])|(?<=\]\s))[ \t]*(?:{_LABEL_ALT})[ \t]*[:：][ \t]*"
    rf"(?P<v>[^\s|:：](?:[^\n\t|:：]*?[^\s|:：])??)"
    rf"(?=[ \t]{{2,}}|[ \t]*[\t|]|[ \t]*$|[ \t]+(?:{_LABEL_ALT})[ \t]*[:：])")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# --- US (D135): kept narrow so values, ranges, dates and units never match ---
_SSN = re.compile(rf"(?<![{_D}\w-])[{_D}]{{3}}[- ][{_D}]{{2}}[- ][{_D}]{{4}}(?![{_D}\w-])")
_MBI_A = "AC-HJKMNP-RT-Y"  # Medicare Beneficiary Identifier letters (no S, L, O, I, B, Z)
_MBI = re.compile(rf"(?<![\w-])[1-9][{_MBI_A}][{_MBI_A}0-9][0-9]-?[{_MBI_A}][{_MBI_A}0-9][0-9]-?"
                  rf"[{_MBI_A}]{{2}}[0-9]{{2}}(?![\w-])")
_US_PHONE = re.compile(rf"(?<![{_D}\w])(?:\+?1[\s.-]?)?(?:\([{_D}]{{3}}\)[\s.-]?|[{_D}]{{3}}[\s.-])[{_D}]{{3}}[\s.-]"
                       rf"[{_D}]{{4}}(?![{_D}])")
_STREET = re.compile(
    r"(?<![\w.])\d{1,6}[A-Z]?[ \t]+(?:[NSEW]\.?[ \t]+)?(?:[A-Z][A-Za-z'-]*\.?[ \t]+){1,4}"
    r"(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Lane|Ln|Court|Ct|Way|Place|Pl|Terrace|Ter|Parkway"
    r"|Pkwy|Highway|Hwy|Circle|Cir|Square|Sq|Trail|Trl)\b\.?"
    r"(?:,?[ \t]+(?:Apt|Apartment|Suite|Ste|Unit|#)\.?[ \t]*#?[A-Za-z0-9-]+)?")  # one line only
_STATES = ("AL|AK|AZ|AR|CA|CO|CT|DE|DC|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC"
           "|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|PR|GU|VI")
_CITY_ZIP = re.compile(rf"(?<![\w])(?:[A-Z][A-Za-z.'-]+ ){{0,2}}[A-Z][A-Za-z.'-]+,? (?:{_STATES}) \d{{5}}(?:-\d{{4}})?"
                       rf"(?![\d\w])")
_MEMBER = re.compile(r"(?<![\w-])[A-Z]{1,4}\d{6,}(?![\w-])")
_DIGITS = re.compile(rf"(?<![{_D}])(?:\+|00)?[{_D}]{{9,}}(?![{_D}])")
_PHONE = re.compile(
    rf"(?<![{_D}\w])(?:(?:\+|00)[{_D}]{{1,3}}[\s-]?|0)[{_D}]{{2}}[\s-][{_D}]{{3}}[\s-]?[{_D}]{{3,4}}(?![{_D}])")


@dataclass
class Pseudonymizer:
    """One per request: mask() every text, then restore() the model's answers."""

    known: list[str] = field(default_factory=list)  # names the caller knows, e.g. the patient's name
    values: list[str] = field(default_factory=list)  # placeholder n -> original text (index n - 1)

    def _ph(self, original: str) -> str:
        if original in self.values:
            return f"[P{self.values.index(original) + 1}]"
        self.values.append(original)
        return f"[P{len(self.values)}]"

    def mask(self, text: str) -> str:
        if not text:
            return text
        for name in sorted({k.strip() for k in self.known if k and len(k.strip()) >= 3}, key=len, reverse=True):
            text = re.sub(re.escape(name), lambda m: self._ph(m.group(0)), text, flags=re.IGNORECASE)

        def field_value(m: re.Match) -> str:
            v = m.group("v")
            if _PH.fullmatch(v):
                return m.group(0)
            s, e = m.span("v")
            return m.group(0)[: s - m.start()] + self._ph(v) + m.group(0)[e - m.start():]

        for _ in range(2):  # a second label can follow a value masked in the first pass ('ID: [P1] Name: ..')
            text = _FIELD.sub(field_value, text)
        for pat in (_EMAIL, _SSN, _MBI, _PHONE, _US_PHONE, _STREET, _CITY_ZIP, _MEMBER, _DIGITS):
            text = pat.sub(lambda m: self._ph(m.group(0)), text)
        return text

    @property
    def count(self) -> int:
        return len(self.values)

    def restore(self, text: str, sent: str) -> str | None:
        """Put the originals back into the model's answer to the masked text `sent`. None (fail closed) when
        a placeholder that was sent is missing or repeated, or the answer has one that was not sent."""
        want = sorted(_PH.findall(sent))
        if sorted(_PH.findall(text)) != want:
            return None
        return _PH.sub(lambda m: self.values[int(m.group(1)) - 1], text)


def mask_text(text: str, known: list[str] | None = None) -> tuple[str, int]:
    """One-way: the masked text and how many identifiers were replaced (nothing to put back)."""
    p = Pseudonymizer(known=list(known or []))
    out = p.mask(text)
    return out, p.count
