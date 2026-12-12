# Layer 0 data stage: final test plan

Built build_test_plan.py on the current files. Full list (one row per document): `downloaded_test_data/TEST_PLAN.csv` (git-ignored).

**Ready** = answer key exists and is trusted. **Needs check** = model-drafted, waiting for a person on the labelling page. **Text only** = text and type keyed, medicine lists not labelled.

| Group | Need (dev) | Ready | Ready, real | Needs check | Text only | Holdout listed | Status |
|---|---|---|---|---|---|---|---|
| G01 Lab report, English | 25 | 33 | 0 | 0 | 0 | 9 | ✅ covered (synthetic only) |
| G02 Lab report, Arabic / mixed (Arab-region labs) | 40 | 92 | 38 | 0 | 0 | 24 | ✅ covered |
| G03 Prescription, printed | 25 | 26 | 0 | 0 | 0 | 9 | ✅ covered (synthetic only) |
| G04 Prescription, handwritten | 40 | 61 | 37 | 0 | 0 | 15 | ✅ covered |
| G05 Radiology report | 20 | 23 | 19 | 0 | 0 | 9 | ✅ covered |
| G06 Discharge summary / clinic note / referral | 20 | 24 | 11 | 0 | 0 | 5 | ✅ covered |
| G07 Vaccination / sick leave / forms / appointments | 20 | 28 | 0 | 0 | 0 | 4 | ✅ covered (synthetic only) |
| G08 Multi-page report (3+ pages, 5+ marked) | 15 | 18 | 0 | 0 | 0 | 5 | ✅ covered (synthetic only) |
| G09 Bad captures: blurry, rotated, dark, poor scan | 25 | 25 | 0 | 0 | 0 | 5 | ✅ covered (synthetic only) |
| G10 Not medical | 25 | 32 | 31 | 0 | 0 | 9 | ✅ covered |
| G11 Specialty tests: pathology, ECG, glasses Rx | 10 | 23 | 20 | 0 | 0 | 4 | ✅ covered |
| G12 Medicine box photos | 10 | 12 | 0 | 0 | 0 | 2 | ✅ covered |
| G13 Financial / admin: invoices, insurance approvals | 10 | 11 | 0 | 0 | 0 | 2 | ✅ covered |
| BEH Behaviour tests: files that must be refused or flagged | 25 | 25 | 0 | 0 | 0 | 8 | ✅ covered |

## Arrival routes (dev)

| Route | Need | Have |
|---|---|---|
| digital_pdf | 60 | 81 ✅ |
| scanned_pdf | 50 | 203 ✅ |
| phone_photo | 60 | 76 ✅ |
| word_docx | 10 | 11 ✅ |
| heic | 10 | 41 ✅ |
| screenshot | 3 | 3 ✅ |
| whatsapp_photo | 3 | 3 ✅ |
| several_photos_one_report | 3 | 3 ✅ |
| refuse_or_flag (behaviour) | 10 | 19 |

Total listed: 543 documents (433 dev, 110 holdout); real: 201; held (real names, not sent to any AI until cleared): 100.

## What is left (needs people, not code)

1. **Team collection, names covered:** ~10 real Arabic-body lab reports (Saudi labs), ~10 Sehhaty sick-leave / vaccination exports, ~5 real medicine-box photos, ~5 real invoices or insurance approvals, ~5 real raw phone photos of prescriptions. These turn the synthetic-only groups (G03, G07, G08, G12, G13) into real-tested groups; they are not needed to choose the model.
2. ~~OK to send held documents~~ **Cleared by Ahmed on 2026-12-07:** the 100 held documents (real names) may go to the AI models under test, only through paid APIs that do not train on the data.

Product gaps found by the data, fixed 2026-12-09: several photos or PDFs of one report can now be sent in one upload (`files` parts, pages in upload order); AVIF photos are read.
