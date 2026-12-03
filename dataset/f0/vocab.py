"""Vocabulary for Feature 0 synthetic documents. All people, IDs and organisations are fictional.

DRUGS: the SFDA registered-drug list needs a manual download (data/external/sfda_local_drugs_2023/raw/).
Until it is saved there, this hand-written list of 50 common drugs on the Saudi market is used
(generic names + common trade names, strength, dosage form, route as a prescriber would write it).
"""

from __future__ import annotations

# (name as printed, strength, form, route printed EN, route printed AR, kind)
DRUGS: list[tuple[str, str, str, str, str, str]] = [
    ("Panadol (Paracetamol)", "500 mg", "tablet", "oral", "بالفم", "tab"),
    ("Augmentin", "1 g", "tablet", "oral", "بالفم", "tab"),
    ("Amoxil (Amoxicillin)", "500 mg", "capsule", "oral", "بالفم", "tab"),
    ("Zithromax (Azithromycin)", "500 mg", "tablet", "oral", "بالفم", "tab"),
    ("Ciprobay (Ciprofloxacin)", "500 mg", "tablet", "oral", "بالفم", "tab"),
    ("Glucophage (Metformin)", "850 mg", "tablet", "oral", "بالفم", "tab"),
    ("Januvia (Sitagliptin)", "100 mg", "tablet", "oral", "بالفم", "tab"),
    ("Amaryl (Glimepiride)", "2 mg", "tablet", "oral", "بالفم", "tab"),
    ("Lipitor (Atorvastatin)", "20 mg", "tablet", "oral", "بالفم", "tab"),
    ("Crestor (Rosuvastatin)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Concor (Bisoprolol)", "5 mg", "tablet", "oral", "بالفم", "tab"),
    ("Norvasc (Amlodipine)", "5 mg", "tablet", "oral", "بالفم", "tab"),
    ("Co-Diovan", "160/12.5 mg", "tablet", "oral", "بالفم", "tab"),
    ("Aspirin Protect", "100 mg", "tablet", "oral", "بالفم", "tab"),
    ("Plavix (Clopidogrel)", "75 mg", "tablet", "oral", "بالفم", "tab"),
    ("Nexium (Esomeprazole)", "40 mg", "capsule", "oral", "بالفم", "tab"),
    ("Controloc (Pantoprazole)", "40 mg", "tablet", "oral", "بالفم", "tab"),
    ("Motilium (Domperidone)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Brufen (Ibuprofen)", "400 mg", "tablet", "oral", "بالفم", "tab"),
    ("Voltaren (Diclofenac)", "50 mg", "tablet", "oral", "بالفم", "tab"),
    ("Euthyrox (Levothyroxine)", "50 mcg", "tablet", "oral", "بالفم", "tab"),
    ("Zyrtec (Cetirizine)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Claritine (Loratadine)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Singulair (Montelukast)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Doxovent (Doxofylline)", "200 mg", "tablet", "oral", "بالفم", "tab"),
    ("Flagyl (Metronidazole)", "500 mg", "tablet", "oral", "بالفم", "tab"),
    ("Vitamin D3 (Cholecalciferol)", "50,000 IU", "capsule", "oral", "بالفم", "tab"),
    ("Ferrous sulfate", "325 mg", "tablet", "oral", "بالفم", "tab"),
    ("Folic acid", "5 mg", "tablet", "oral", "بالفم", "tab"),
    ("Augmentin suspension", "457 mg/5 mL", "suspension", "oral", "بالفم", "syrup"),
    ("Adol syrup (Paracetamol)", "120 mg/5 mL", "syrup", "oral", "بالفم", "syrup"),
    ("Ventolin inhaler (Salbutamol)", "100 mcg/puff", "inhaler", "inhaled", "استنشاق", "inhaler"),
    ("Seretide Diskus", "250/50 mcg", "inhaler", "inhaled", "استنشاق", "inhaler"),
    ("Symbicort Turbuhaler", "160/4.5 mcg", "inhaler", "inhaled", "استنشاق", "inhaler"),
    ("Pulmicort (Budesonide) nebules", "0.5 mg/2 mL", "nebuliser", "inhaled", "استنشاق", "inhaler"),
    ("Tobradex eye drops", "0.3%/0.1%", "eye drops", "eye drops", "قطرة للعين", "drops"),
    ("Systane eye drops", "—", "eye drops", "eye drops", "قطرة للعين", "drops"),
    ("Ciprodex ear drops", "0.3%/0.1%", "ear drops", "ear drops", "قطرة للأذن", "drops"),
    ("Otrivin nasal spray", "0.1%", "nasal spray", "nasal", "بخاخ للأنف", "drops"),
    ("Lantus (Insulin glargine)", "100 units/mL", "injection", "SC", "تحت الجلد", "injection"),
    ("NovoRapid (Insulin aspart)", "100 units/mL", "injection", "SC", "تحت الجلد", "injection"),
    ("Clexane (Enoxaparin)", "40 mg/0.4 mL", "injection", "SC", "تحت الجلد", "injection"),
    ("Rocephin (Ceftriaxone)", "1 g", "injection", "IM", "في العضل", "injection"),
    ("Neurobion injection", "3 mL", "injection", "IM", "في العضل", "injection"),
    ("Fucidin cream", "2%", "cream", "topical", "موضعي", "topical"),
    ("Betnovate cream", "0.1%", "cream", "topical", "موضعي", "topical"),
    ("Daktarin oral gel", "2%", "gel", "oral", "بالفم", "topical"),
    ("Duphaston (Dydrogesterone)", "10 mg", "tablet", "oral", "بالفم", "tab"),
    ("Lyrica (Pregabalin)", "75 mg", "capsule", "oral", "بالفم", "tab"),
    ("Xarelto (Rivaroxaban)", "20 mg", "tablet", "oral", "بالفم", "tab"),
]

# Frequency notations as written on Saudi/Gulf prescriptions (printed form, meaning for documentation only).
FREQUENCIES = [
    "1+0+1", "1+1+1", "0+0+1", "1+0+0", "١×٣", "١×٢", "مرة يوميا", "مرتين يوميا", "once daily", "twice daily",
    "TID", "BID", "OD", "q8h", "every 6 hours PRN", "2 puffs BID", "2 puffs PRN", "1 drop TID", "عند اللزوم",
]
DURATIONS = ["for 7 days", "for 5 days", "for 10 days", "for 3 months", "مستمر / continue", "continue", "لمدة أسبوع",
             "لمدة ١٠ أيام", "until review"]
INSTRUCTIONS = ["after meals", "before breakfast", "at bedtime", "بعد الأكل", "قبل النوم", "shake well",
                "rinse mouth after use", None, None, None]

# Error patterns reported for handwritten Saudi prescriptions (Al-Qassim study, DOI 10.1177/2050312120977153):
# missing dose, missing frequency, missing duration, non-standard abbreviations, poor legibility.
ALQASSIM_PATTERNS = ["missing_dose", "missing_frequency", "missing_duration", "abbreviation", "poor_legibility"]
ABBREVIATIONS = {"once daily": "OD", "twice daily": "BID", "TID": "t.i.d.", "every 6 hours PRN": "q6h prn"}

# MOH-style bilingual vaccine names (vocabulary written for this generator; the MOH schedule PDF's text
# layer is mojibake, see reports/text_layer_external.csv).
VACCINES = [
    ("BCG", "السل"), ("Hepatitis B (HepB)", "التهاب الكبد ب"), ("Hexavalent (DTaP-IPV-Hib-HepB)", "السداسي"),
    ("Pneumococcal conjugate (PCV13)", "المكورات الرئوية"), ("Rotavirus", "الروتا"), ("MMR", "الثلاثي الفيروسي"),
    ("Varicella", "الجديري المائي"), ("Influenza (seasonal)", "الإنفلونزا الموسمية"),
    ("Meningococcal ACWY", "الحمى الشوكية"), ("Polio (OPV)", "شلل الأطفال الفموي"),
    ("Pneumococcal polysaccharide (PPSV23)", "المكورات الرئوية عديد السكاريد"), ("Td booster", "الثنائي البالغين"),
]

HOSPITALS = [
    ("Demo Valley General Hospital (fictional)", "مستشفى الوادي العام النموذجي"),
    ("Sample Crescent Medical Center (fictional)", "مركز الهلال الطبي التجريبي"),
    ("Mock Palm Specialist Hospital (fictional)", "مستشفى النخلة التخصصي الافتراضي"),
    ("Test Oasis Primary Care Center (fictional)", "مركز الواحة للرعاية الأولية (تجريبي)"),
]
CLINICS = ["Family Medicine / طب الأسرة", "Internal Medicine / الباطنة", "Pediatrics / الأطفال",
           "ENT / الأنف والأذن والحنجرة", "Ophthalmology / العيون", "Chest / الصدرية"]

RADIOLOGY = [
    ("Chest X-ray PA view", "أشعة سينية للصدر",
     "Findings: Clear lung fields. Normal cardiac silhouette. No pleural effusion. No acute bony abnormality.",
     "Impression: No acute cardiopulmonary findings on this synthetic study."),
    ("Ultrasound abdomen", "أشعة صوتية للبطن",
     "Findings: Liver normal in size with homogeneous echotexture. Gallbladder without stones. Kidneys normal.",
     "Impression: Normal abdominal ultrasound (synthetic study)."),
    ("CT brain without contrast", "أشعة مقطعية للدماغ بدون صبغة",
     "Findings: No intracranial haemorrhage or mass effect. Ventricles normal in size. No midline shift.",
     "Impression: No acute intracranial abnormality (synthetic study)."),
    ("MRI lumbar spine", "رنين مغناطيسي للفقرات القطنية",
     "Findings: Mild disc bulge at L4-L5 without nerve root compression. Normal vertebral body heights.",
     "Impression: Mild degenerative change at L4-L5 (synthetic study)."),
]
RADIOLOGY_AR_BODY = [
    "النتائج: الرئتان صافيتان، وحجم القلب طبيعي، ولا يوجد انصباب جنبي.",
    "الانطباع: لا توجد نتائج حادة في هذه الدراسة التجريبية.",
]

NON_MEDICAL = [
    "Fictional Café Menu (synthetic)", "Espresso 9.00 SAR", "Cappuccino 14.00 SAR", "Date cake 18.00 SAR",
    "Saffron tea 7.00 SAR", "Thank you for visiting. This document is not medical.",
]
