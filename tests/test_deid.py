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
