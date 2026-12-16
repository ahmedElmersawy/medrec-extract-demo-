"""medrec.deid: identifiers out, clinical content kept, placeholders put back or the answer dropped."""

from __future__ import annotations

import pytest

from medrec.deid import Pseudonymizer, mask_text

MASKED = [
    ("Patient Name: Ahmed Ali Hassan    Age: 45 Y", "Patient Name: [P1]    Age: 45 Y"),
    ("MRN: 00123456   Date: 15/03/2026", "MRN: [P1]   Date: 15/03/2026"),
    ("Name: Sara Mohammed | DOB: 12/04/1980 | File No.: 778899",
     "Name: [P1] | DOB: [P2] | File No.: [P3]"),
    ("Iqama No: 2345678901 Name: John Smith", "Iqama No: [P1] Name: [P2]"),
    ("اسم المريض: محمد عبدالله القحطاني    العمر: 54", "اسم المريض: [P1]    العمر: 54"),
    ("الاسم: سارة | تاريخ الميلاد: ١٢/٠٤/١٩٨٠", "الاسم: [P1] | تاريخ الميلاد: [P2]"),
    ("رقم الهوية: ١٠٢٣٤٥٦٧٨٩", "رقم الهوية: [P1]"),
    ("Referring Doctor: Dr. Khalid Omar", "Referring Doctor: [P1]"),
    ("Call 0551234567 or +966 55 123 4567 or 055 123 4567", "Call [P3] or [P1] or [P2]"),
    ("write to a.b@example.com today", "write to [P1] today"),
]
KEPT = [
    "Test Name: Hemoglobin   Result: 13.5 g/dL   Ref: 13.0 - 17.0",
    "Hemoglobin 13.5 g/dL 13.0 - 17.0",
    "Platelets 250 x10^9/L",
    "Collected: 2026-03-15 10:30:22",
    "Organization: King Fahad Hospital",
    "Doctor's note: take with food",
    "Drug name: Metformin 500 mg twice daily",
    "HbA1c 7.2 %   Vitamin B12 350 pg/mL",
    "الهيموجلوبين ١٣٫٥ جم/دل",
]


@pytest.mark.parametrize(("text", "want"), MASKED)
def test_identifiers_are_replaced(text, want):
    assert mask_text(text)[0] == want


@pytest.mark.parametrize("text", KEPT)
def test_clinical_content_is_kept(text):
    assert mask_text(text) == (text, 0)


def test_known_names_anywhere_and_same_value_same_placeholder():
    p = Pseudonymizer(known=["Test Person"])
    out = p.mask("I am Test Person. Name: test person. Phone 0551234567, again 0551234567.")
    assert out == "I am [P1]. Name: [P2]. Phone [P3], again [P3]." and p.values[:2] == ["Test Person", "test person"]


def test_restore_puts_originals_back():
    p = Pseudonymizer(known=["Test Person"])
    sent = p.mask("My name is Test Person, call 0551234567.")
    assert p.restore("اسمي [P1]، اتصل على [P2].", sent) == "اسمي Test Person، اتصل على 0551234567."


@pytest.mark.parametrize("answer", ["اسمي [P1].", "[P1] [P2] [P2]", "[P1] [P2] [P3]", "[P 1] [P2]"])
def test_restore_fails_closed_when_placeholders_change(answer):
    p = Pseudonymizer(known=["Test Person"])
    sent = p.mask("My name is Test Person, call 0551234567.")
    assert p.restore(answer, sent) is None


def test_text_without_identifiers_round_trips():
    p = Pseudonymizer()
    sent = p.mask("headache for three weeks")
    assert sent == "headache for three weeks" and p.restore("صداع منذ ثلاثة أسابيع", sent) == "صداع منذ ثلاثة أسابيع"


# ---------- US identifiers (D135). Every value here is made up. ----------
US_MASKED = [
    ("SSN: 123-45-6789", "SSN: [P1]"),
    ("ssn on file 123-45-6789, verified", "ssn on file [P1], verified"),
    ("Social Security Number: 123 45 6789", "Social Security Number: [P1]"),
    ("Medicare ID: 1EG4-TE5-MK73", "Medicare ID: [P1]"),
    ("beneficiary 1EG4TE5MK73 enrolled", "beneficiary [P1] enrolled"),
    ("Call (555) 123-4567 or 555-123-4567 or 555.123.4567", "Call [P1] or [P2] or [P3]"),
    ("Fax: +1 555 123 4567", "Fax: [P1]"),
    ("Patient lives at 1234 N Maple Ave, Apt 4B in town", "Patient lives at [P1] in town"),
    ("742 Evergreen Terrace", "[P1]"),
    ("Springfield, IL 62704", "[P1]"),
    ("New York, NY 10001-1234", "[P1]"),
    ("Member ID: XYZ123456789   Group #: 00456", "Member ID: [P1]   Group #: [P2]"),
    ("card W123456789 on file", "card [P1] on file"),
    ("Subscriber: Test Person Alpha   Acct #: 778899", "Subscriber: [P1]   Acct #: [P2]"),
    ("Member: Test Person Eta      Member ID: W123456789", "Member: [P1]      Member ID: [P2]"),
    ("Pt: Test Person Beta    DOB: 04/12/1980", "Pt: [P1]    DOB: [P2]"),
    ("Ordering Provider: Test Doctor MD", "Ordering Provider: [P1]"),
]
US_KEPT = [
    "Glucose, Fasting 112 mg/dL 65 - 99 H",
    "WBC 6.2 x10E3/uL 3.4-10.8",
    "Hemoglobin A1c 6.1 % of total Hgb 4.8-5.6",
    "eGFR 85 mL/min/1.73 >59",
    "Collected: 04/03/2026 08:15 AM   Reported: 04/04/2026",
    "Organization: Fictional Labs, Burlington, NC",
    "Metformin 500 mg tablet, take 1 tablet by mouth twice daily",
    "NDC 0002-1433-80",
    "Cholesterol, Total 214 mg/dL 100-199",
    "Vitamin D, 25-Hydroxy 32.1 ng/mL 30.0-100.0",
    "Blood pressure 128/82 mmHg, pulse 72",
]


@pytest.mark.parametrize(("text", "want"), US_MASKED)
def test_us_identifiers_are_replaced(text, want):
    assert mask_text(text)[0] == want


@pytest.mark.parametrize("text", US_KEPT)
def test_us_clinical_content_is_kept(text):
    assert mask_text(text) == (text, 0)


def test_us_lab_report_header_end_to_end():
    text = ("Patient: Test Person Gamma          DOB: 03/14/1975\n"
            "Address: 55 Oak Lane, Springfield, IL 62704\n"
            "Phone: (555) 010-2233   Member ID: ABC987654321\n"
            "Test                Result   Units    Reference\n"
            "Glucose             98       mg/dL    65-99\n"
            "Creatinine          0.91     mg/dL    0.57-1.00\n")
    out, n = mask_text(text)
    for secret in ("Gamma", "03/14/1975", "Oak Lane", "62704", "010-2233", "987654321"):
        assert secret not in out, secret
    for kept in ("Glucose             98       mg/dL    65-99", "Creatinine          0.91     mg/dL    0.57-1.00"):
        assert kept in out
    assert n == 5  # name, birth date, address line, phone, member number


def test_an_address_never_spans_lines():
    assert mask_text("Report date: 4 March 2026\n\nDear Dr. Test Doctor,")[0].startswith("Report date: 4 March 2026\n")
