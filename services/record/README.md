# Layer 1: Patient record & timeline

Merges all of a patient's Layer 0 JSON documents into one record: a dated timeline of documents, each test as a
series over time (the same test from different labs and languages together), medicines with their dose
history, vitals, and allergies and conditions. Layer 2 (doctor visit brief) and Layer 4 (assistant) read this record.

**Code only, no AI model.** Values are copied as printed and never converted. Nothing is compared with normal
ranges; the only arithmetic is the change between the two latest results. The service stores nothing: the
backend sends the documents and stores the record. Design and rules: `docs/DESIGN_layer1_record.md`.

## Run it

```bash
make record          # http://localhost:8002/docs   (needs INTERNAL_API_KEY in the environment)
make record-test
docker build -f services/record/Dockerfile -t medrec-record .   # from the repo root
```

## API

`POST /api/v1/ai/build-record` with header `X-Internal-API-Key`.

```json
{"documents": [
  {"document_id": "doc_1", "extraction": { "...": "the Layer 0 JSON, v1 or v1.1, as returned" }},
  {"document_id": "doc_2", "needs_review": true, "extraction": { "...": "a v1 answer; needs_review from its X-Needs-Review header" }}
]}
```

Answer (shortened):

```json
{
  "status": "success",
  "notice": "Merged from the patient's documents. Values are copied as printed; ...",
  "documents": [{"document_id": "doc_2", "date": "2026-04-12", "document_type": "laboratory_report",
                 "organization": "...", "n_labs": 12, "n_medications": 0, "n_vitals": 0,
                 "needs_review": false, "duplicate_of": null}],
  "tests": [{
    "test_key": "cat:hba1c|%", "name": "HbA1c", "other_names": ["Glycated hemoglobin"], "catalog_id": "hba1c",
    "unit": "%",
    "results": [{"date": "2026-01-10", "value": "7.2", "reference_range": "4 - 5.6", "flag": "H",
                 "document_ids": ["doc_1"], "pages": [{"document_id": "doc_1", "page": 2}]},
                {"date": "2026-04-12", "value": "6.4", "reference_range": null, "flag": null,
                 "document_ids": ["doc_2"]}],
    "latest": {"date": "2026-04-12", "value": "6.4", "...": "..."},
    "change": {"from_date": "2026-01-10", "to_date": "2026-04-12", "from_value": "7.2", "to_value": "6.4",
               "difference": "-0.8", "percent": "-11.1", "days": 92},
    "conflicting_dates": []
  }],
  "medications": [{"medication_key": "metformin 500mg", "name": "Metformin 500 mg", "other_names": [],
                   "history": [{"dosage": "500 mg", "frequency": "1+0+1", "first_seen": "2026-01-10",
                                "last_seen": "2026-04-12", "document_ids": ["doc_1", "doc_2"], "...": "..."}],
                   "last_seen": "2026-04-12"}],
  "vitals": [{"vital_key": "heart rate|count/min", "name": "Heart rate", "unit": "count/min",
              "readings": [{"measured_at": "2026-03-03 08:00:00 +0300", "value": "68"}], "latest": {"...": "..."}}],
  "allergies": [{"allergy_key": "penicillin", "substance": "Penicillin", "other_names": [], "category": "medication",
                 "criticality": "high", "reactions": "Hives; Wheezing", "clinical_status": "active",
                 "verification_status": "confirmed", "recorded_at": "2025-11-02", "last_seen": "2026-02-10",
                 "document_ids": ["doc_3"]}],
  "conditions": [{"condition_key": "type 2 diabetes mellitus", "name": "Type 2 diabetes mellitus", "other_names": [],
                  "category": "problem-list-item", "clinical_status": "active", "verification_status": "confirmed",
                  "onset": "2019", "recorded_at": "2020-01-15", "last_seen": "2026-02-10",
                  "document_ids": ["doc_3"]}],
  "review_reasons": []
}
```

Every result, medicine dose entry, allergy and condition also has `pages`: the document and page each was read
from (Layer 0 v1.1 `page`), so the assistant can cite the exact page. Empty when no page is known (structured
files, v1 answers). Shortened out of most items above.

### Patient summary export (FHIR)

`POST /api/v1/ai/patient-summary` with the same `{"documents": [...]}` (plus, only if the patient chose to include
them, `"patient": {"name", "birth_date", "gender"}`) builds the record and returns it as **one FHIR R4 document
Bundle shaped as an International Patient Summary** (`application/fhir+json`). Another app or a hospital system can
read it; this service's own Layer 0 FHIR reader reads it back with the same facts (tested).

| Record | Becomes |
|---|---|
| allergies | `AllergyIntolerance` (status codes, criticality, category, reactions, recorded date); no status stated → `active` + `unconfirmed` with a note saying so (FHIR requires one; D126) |
| conditions | `Condition` (status when stated, category, onset: a date, or the text as written) |
| each medicine dose entry | `MedicationStatement`, status `unknown` (documents do not prove it is taken now), first and last date listed |
| dated test results | `Observation` (laboratory): a plain number as `valueQuantity` with the printed digits (`13.50` stays `13.50`) and `<`/`>`, otherwise `valueString`; reference range and printed flag as text |
| vitals with a time | `Observation` (vital-signs), with the LOINC code and UCUM unit code when the name and unit are known ones; a systolic and a diastolic reading at the same time become one blood-pressure panel |

Nothing is filled in (one exception, allergies above): a missing name or birth date gets the standard data-absent-reason
extension; the required allergies / problems / medicines sections say `emptyReason: unavailable` when empty (the
documents did not say, which is not "none"). Undated results and vitals without a time are left out and counted in
the `X-Summary-Skipped` header and the section text. Checked with the official HL7 FHIR validator against IPS 2.0.0: 0 errors on the made-up summaries in
`tools/validate_ips.py`, which runs in CI (the `fhir-validator` job). The test page's My record tab has a "Download patient summary (FHIR)" button (never sends a name).

### Rules in short

| Topic | Rule |
|---|---|
| Same test | Test catalog (Arabic + English synonyms; the unit breaks ties), else exact match after normalization |
| Units | One series per unit; never converted; the same test in two units → `same_test_in_different_units` |
| Change | Only between the two latest dated plain numbers in one unit (no `<0.5`, no text); decimals as printed |
| Dates | The document's `report_date` (ISO). None → the result is undated, never used for change → `undated_results` |
| Same report twice | One point listing both documents; the later document gets `duplicate_of` → `duplicate_documents` |
| Different values, same day | Both kept → `conflicting_values` |
| Medicines | Grouped by name with strength ("500 mg" = "500mg"; "tablet" ignored); one history entry per dose/frequency/route |
| Allergies, conditions | From FHIR / Apple Health / health-link files. One entry per normalized name, listing every document; details (status, reactions, criticality) are the newest dated document's, never mixed field by field. Not stated as inactive / resolved / in remission first |
| Layer 0 flagged a document | `source_needs_review` |

Limits: `MAX_DOCUMENTS` (500), `MAX_ITEMS` (50 000 results + medicines + vitals + allergies + conditions), 20 MB body → 413.
Errors: `{"status": "error", "error_code", "message", "request_id"}`; messages and logs never contain medical data.
