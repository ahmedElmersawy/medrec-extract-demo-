# Layer 1: Patient record & timeline (design)

Product order chosen on 2026-12-09: 0 Ingestion → **1 Patient record & timeline** → 2 Doctor visit brief (PDF)
→ 3 Visit recorder / scribe → 4 Assistant & plain-language summaries.

## What it does

Takes every Layer 0 JSON document of one patient and returns ONE record: a dated timeline of documents, each
test as a series over time (the same test from different labs together), medicines with their dose history,
and vitals as series, and allergies and conditions as one entry each. Layer 2 (visit brief) and Layer 4 (assistant) read this record instead of loose documents.

## Decisions

| # | Decision | Why |
|---|---|---|
| R1 | **Stateless service.** The backend sends all of a patient's Layer 0 JSON; the service returns the record and keeps nothing. The backend stores documents and records. | Same zero-retention rule as Layer 0; the database stays in one place (the backend). Rebuilding from documents means a bug fix corrects every record. |
| R2 | **No AI model.** Everything is code. | Merging must be exact and repeatable; no model cost; nothing to hallucinate. |
| R3 | **Same test across labs:** the test catalog (`config/tests_catalog.yaml`) first (Arabic and English synonyms, unit breaks ties), else the normalized printed name. | The catalog already matches "Hb", "Hemoglobin", "الهيموجلوبين". Unknown names are only merged when they match exactly after normalization: a wrong merge is worse than a missed one. |
| R4 | **A series = one test in one unit.** Values are never converted; the same test in two units is two series, with a review flag. | Unit conversion is a clinical step (and was deferred in Layer 0). |
| R5 | **Change over time = arithmetic only:** previous value, latest value, difference, percent, days between, for two dated numbers in the same unit with no `<`/`>`. No "better/worse", no normal/abnormal. The flag printed on the report is copied as printed. | Interpretation is Layer 4 (SFDA risk). Facts and arithmetic are safe and are what a doctor's brief needs. |
| R6 | **Dates:** a result's date is its document's `report_date` (ISO, from Layer 0). Without one, the result is kept as undated (sorted last, never used for change) and flagged. Vitals use their own `measured_at`. | Never invent a date. The upload date is not the test date. |
| R7 | **Duplicates and conflicts:** the same value for the same test on the same date from two documents is ONE point listing both documents (the same report sent twice). Different values on the same date are both kept and flagged `conflicting_values`. A document identical to an earlier one is marked `duplicate_of`. | Patients send the same report by upload, email and WhatsApp. |
| R8 | **Medicines:** grouped by normalized name (strength kept, dosage-form words like "tablet" ignored); each distinct dose/frequency/route is one history entry with first and last date seen. The record does not say whether a medicine is current. | Documents show what was prescribed, not what is taken now. |
| R9 | **Review flags** (in code): `conflicting_values`, `undated_results`, `same_test_in_different_units`, `results_without_test_name`, `source_needs_review` (a Layer 0 document was flagged), `duplicate_documents`. | Same fail-closed approach as Layer 0. |
| R10 | Logs carry ids, counts and timings only; never names, values or dates. | Same rule as Layer 0. |
| R11 | **Allergies and conditions** (from structured files: FHIR, Apple Health, health links; and, since D125/D127, read by the model from pages, with only the name, reactions or onset and the page, never a status): one entry per normalized name, listing every document that has it. Status, reactions, criticality and dates are copied from the newest dated document's entry as a whole (an undated document never overrides a dated one). Status is shown as written; inactive, resolved and in-remission entries are kept but listed last. No judgement of severity. | A doctor needs every allergy the patient ever had recorded; the newest record is the best statement of its status, and mixing fields from different records would create a record no one wrote. |

| R12 | **Patient summary export** (`POST /api/v1/ai/patient-summary`): the record as one FHIR R4 document Bundle shaped as an International Patient Summary. Values copied exactly (decimals keep their digits), printed flags as text, medicines with status `unknown`; anything not known is marked absent (data-absent-reason, `emptyReason: unavailable`), never filled in. Undated results are left out and counted. Name and birth date only when the backend sends them. One exception (D126): FHIR requires a status on every allergy, so one listed without it is exported as active and unconfirmed with a note saying so. Checked with the official HL7 FHIR validator (IPS 2.0.0) in CI. | The standard format other apps and hospital systems read; the first half of a shareable QR link (the hosting is still to be decided). |

## API

`POST /api/v1/ai/build-record` with `{"documents": [{"document_id": "...", "extraction": <Layer 0 JSON, v1 or v1.1>}]}`
→ `{"documents": [timeline], "tests": [...], "medications": [...], "vitals": [...], "allergies": [...], "conditions": [...], "review_reasons": [...]}`.
Details: `services/record/README.md`.
