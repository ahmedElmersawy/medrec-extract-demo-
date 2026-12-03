# Ingestion failures — 20 worst documents (2026-12-03 17:41 UTC)

**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers test the pipeline and the scorer, they are NOT model results.**

## `f0_126_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: encrypted_document

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_126_negative_negative.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": null,
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {
   "error_code": "encrypted_document",
   "http_status": 422
  }
 },
 "actual": {
  "error_code": "encrypted_document"
 }
}
```

</details>

## `f0_128_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: empty_file

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_128_negative_negative.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": null,
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {
   "error_code": "empty_file",
   "http_status": 400
  }
 },
 "actual": {
  "error_code": "empty_file"
 }
}
```

</details>

## `f0_129_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: too_many_pages

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_129_negative_negative.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": null,
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {
   "error_code": "too_many_pages",
   "http_status": 413
  }
 },
 "actual": {
  "error_code": "too_many_pages"
 }
}
```

</details>

## `f0_127_negative_negative` (synthetic_f0, other, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: legacy_doc_unsupported

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_127_negative_negative.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": null,
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {
   "error_code": "legacy_doc_unsupported",
   "http_status": 415
  }
 },
 "actual": {
  "error_code": "legacy_doc_unsupported"
 }
}
```

</details>

## `f0_091_docx_lab_docx` (synthetic_f0, docx, en)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_091_docx_lab_docx.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-07-19",
  "labs": [
   {
    "test_name_raw": "TSH",
    "value_raw": "3.20",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 - 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T4",
    "value_raw": "1.09",
    "unit_raw": "ng/dL",
    "ref_range_raw": "0.80 - 1.80",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T3",
    "value_raw": "4.0",
    "unit_raw": "pg/mL",
    "ref_range_raw": "2.3 - 4.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Fasting Blood Glucose",
    "value_raw": "4.7",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.9 - 5.6",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Creatinine",
    "value_raw": "0.78",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 - 1.30",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "14",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7 - 20",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Sodium",
    "value_raw": "137",
    "unit_raw": "mmol/L",
    "ref_range_raw": "135 - 145",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "4.7",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5 - 5.1",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "25-OH Vitamin D",
    "value_raw": "18.8",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 100",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Vitamin B12",
    "value_raw": "660",
    "unit_raw": "pg/mL",
    "ref_range_raw": "200 - 900",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Ferritin",
    "value_raw": "15",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 400",
    "flag_printed": "L",
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_091_docx_lab_docx",
  "document_id": "f0_091_docx_lab_docx",
  "extraction_method": "docx_text_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "Mock Palm Hospital Laboratory (fictional)",
  "report_date": "2026-07-19",
  "report_date_original": "2026-07-19",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "docx_text",
    "reason": "docx"
   }
  ],
  "labs": [
   {
    "test_name": "TSH",
    "value": "3.20",
    "unit": "µIU/mL",
    "reference_range": "0.40 - 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T4",
    "value": "1.09",
    "unit": "ng/dL",
    "reference_range": "0.80 - 1.80",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T3",
    "value": "4.0",
    "unit": "pg/mL",
    "reference_range": "2.3 - 4.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Fasting Blood Glucose",
    "value": "4.7",
    "unit": "mmol/L",
    "reference_range": "3.9 - 5.6",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Creatinine",
    "value": "0.78",
    "unit": "mg/dL",
    "reference_range": "0.70 - 1.30",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Blood Urea Nitrogen",
    "value": "14",
    "unit": "mg/dL",
    "reference_range": "7 - 20",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Sodium",
    "value": "137",
    "unit": "mmol/L",
    "reference_range": "135 - 145",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Potassium",
    "value": "4.7",
    "unit": "mmol/L",
    "reference_range": "3.5 - 5.1",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "25-OH Vitamin D",
    "value": "18.8",
    "unit": "ng/mL",
    "reference_range": "30 - 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Vitamin B12",
    "value": "660",
    "unit": "pg/mL",
    "reference_range": "200 - 900",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Ferritin",
    "value": "15",
    "unit": "ng/mL",
    "reference_range": "30 - 400",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `f0_094_docx_lab_docx` (synthetic_f0, docx, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_094_docx_lab_docx.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-10-30",
  "labs": [
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "88",
    "unit_raw": "mg/dL",
    "ref_range_raw": "٧٠ - ١٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "السكر التراكمي",
    "value_raw": "٦٫٠",
    "unit_raw": "%",
    "ref_range_raw": "٤٫٠ - ٥٫٦",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "١١٥",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ٢٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الضار",
    "value_raw": "٢٠١",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ١٣٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول النافع",
    "value_raw": "21",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> ٤٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الدهون الثلاثية",
    "value_raw": "١٧٨",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "٥٫٠",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.9 - 5.6",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكرياتينين",
    "value_raw": "1.21",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 - 1.30",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "اليوريا",
    "value_raw": "18",
    "unit_raw": "mg/dL",
    "ref_range_raw": "٧ - ٢٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الصوديوم",
    "value_raw": "142",
    "unit_raw": "mmol/L",
    "ref_range_raw": "١٣٥ - ١٤٥",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "البوتاسيوم",
    "value_raw": "٤٫٨",
    "unit_raw": "mmol/L",
    "ref_range_raw": "٣٫٥ - ٥٫١",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_094_docx_lab_docx",
  "document_id": "f0_094_docx_lab_docx",
  "extraction_method": "docx_text_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مركز الهلال التجريبي للتشخيص / Sample Crescent Diagnostics (fictional)",
  "report_date": "2026-10-30",
  "report_date_original": "٣٠/١٠/٢٠٢٦",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "docx_text",
    "reason": "docx"
   }
  ],
  "labs": [
   {
    "test_name": "سكر الدم الصائم",
    "value": "88",
    "unit": "mg/dL",
    "reference_range": "٧٠ - ١٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "السكر التراكمي",
    "value": "٦٫٠",
    "unit": "%",
    "reference_range": "٤٫٠ - ٥٫٦",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الكلي",
    "value": "١١٥",
    "unit": "mg/dL",
    "reference_range": "< ٢٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الضار",
    "value": "٢٠١",
    "unit": "mg/dL",
    "reference_range": "< ١٣٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول النافع",
    "value": "21",
    "unit": "mg/dL",
    "reference_range": "> ٤٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الدهون الثلاثية",
    "value": "١٧٨",
    "unit": "mg/dL",
    "reference_range": "< 150",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "سكر الدم الصائم",
    "value": "٥٫٠",
    "unit": "mmol/L",
    "reference_range": "3.9 - 5.6",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكرياتينين",
    "value": "1.21",
    "unit": "mg/dL",
    "reference_range": "0.70 - 1.30",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "اليوريا",
    "value": "18",
    "unit": "mg/dL",
    "reference_range": "٧ - ٢٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الصوديوم",
    "value": "142",
    "unit": "mmol/L",
    "reference_range": "١٣٥ - ١٤٥",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "البوتاسيوم",
    "value": "٤٫٨",
    "unit": "mmol/L",
    "reference_range": "٣٫٥ - ٥٫١",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `f0_095_docx_lab_docx` (synthetic_f0, docx, en)

silent error: **False** · wrong/invented values: 0 · labs matched 10/10 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_095_docx_lab_docx.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "C-Reactive Protein",
    "value_raw": "3.9",
    "unit_raw": "mg/L",
    "ref_range_raw": "< 5.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Fasting Blood Glucose",
    "value_raw": "86",
    "unit_raw": "mg/dL",
    "ref_range_raw": "70 - 100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HbA1c",
    "value_raw": "5.1",
    "unit_raw": "%",
    "ref_range_raw": "4.0 - 5.6",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Total Cholesterol",
    "value_raw": "5.54",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 5.2",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "LDL Cholesterol",
    "value_raw": "3.09",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 3.4",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "0.54",
    "unit_raw": "mmol/L",
    "ref_range_raw": "> 1.0",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "2.38",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 1.7",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "TSH",
    "value_raw": "1.72",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 - 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T4",
    "value_raw": "1.03",
    "unit_raw": "ng/dL",
    "ref_range_raw": "0.80 - 1.80",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T3",
    "value_raw": "2.7",
    "unit_raw": "pg/mL",
    "ref_range_raw": "2.3 - 4.2",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_095_docx_lab_docx",
  "document_id": "f0_095_docx_lab_docx",
  "extraction_method": "docx_text_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "Sample Crescent Diagnostics (fictional)",
  "report_date": null,
  "report_date_original": "01/07/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "docx_text",
    "reason": "docx"
   }
  ],
  "labs": [
   {
    "test_name": "C-Reactive Protein",
    "value": "3.9",
    "unit": "mg/L",
    "reference_range": "< 5.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Fasting Blood Glucose",
    "value": "86",
    "unit": "mg/dL",
    "reference_range": "70 - 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HbA1c",
    "value": "5.1",
    "unit": "%",
    "reference_range": "4.0 - 5.6",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Total Cholesterol",
    "value": "5.54",
    "unit": "mmol/L",
    "reference_range": "< 5.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "LDL Cholesterol",
    "value": "3.09",
    "unit": "mmol/L",
    "reference_range": "< 3.4",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HDL Cholesterol",
    "value": "0.54",
    "unit": "mmol/L",
    "reference_range": "> 1.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Triglycerides",
    "value": "2.38",
    "unit": "mmol/L",
    "reference_range": "< 1.7",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "TSH",
    "value": "1.72",
    "unit": "µIU/mL",
    "reference_range": "0.40 - 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T4",
    "value": "1.03",
    "unit": "ng/dL",
    "reference_range": "0.80 - 1.80",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T3",
    "value": "2.7",
    "unit": "pg/mL",
    "reference_range": "2.3 - 4.2",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": [
   "report_date_ambiguous_day_month"
  ]
 }
}
```

</details>

## `f0_097_docx_lab_docx` (synthetic_f0, docx, en)

silent error: **False** · wrong/invented values: 0 · labs matched 19/19 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_097_docx_lab_docx.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-09-18",
  "labs": [
   {
    "test_name_raw": "TSH",
    "value_raw": "0.22",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 - 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T4",
    "value_raw": "1.56",
    "unit_raw": "ng/dL",
    "ref_range_raw": "0.80 - 1.80",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T3",
    "value_raw": "5.0",
    "unit_raw": "pg/mL",
    "ref_range_raw": "2.3 - 4.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Creatinine",
    "value_raw": "1.17",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 - 1.30",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "17",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7 - 20",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Sodium",
    "value_raw": "132",
    "unit_raw": "mmol/L",
    "ref_range_raw": "135 - 145",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "4.9",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5 - 5.1",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "C-Reactive Protein",
    "value_raw": "3.3",
    "unit_raw": "mg/L",
    "ref_range_raw": "< 5.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "WBC",
    "value_raw": "13.4",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0 - 11.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "4.74",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50 - 5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "13.9",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0 - 17.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "53.5",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "74.1",
    "unit_raw": "fL",
    "ref_range_raw": "80.0 - 100.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "29.7",
    "unit_raw": "pg",
    "ref_range_raw": "27.0 - 33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "31.3",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0 - 36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "13.4",
    "unit_raw": "%",
    "ref_range_raw": "11.5 - 14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "272",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150 - 400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "44.2",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 75.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "27.1",
    "unit_raw": "%",
    "ref_range_raw": "20.0 - 45.0",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_097_docx_lab_docx",
  "document_id": "f0_097_docx_lab_docx",
  "extraction_method": "docx_text_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "Mock Palm Hospital Laboratory (fictional)",
  "report_date": "2026-09-18",
  "report_date_original": "18/09/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "docx_text",
    "reason": "docx"
   }
  ],
  "labs": [
   {
    "test_name": "TSH",
    "value": "0.22",
    "unit": "µIU/mL",
    "reference_range": "0.40 - 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T4",
    "value": "1.56",
    "unit": "ng/dL",
    "reference_range": "0.80 - 1.80",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T3",
    "value": "5.0",
    "unit": "pg/mL",
    "reference_range": "2.3 - 4.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Creatinine",
    "value": "1.17",
    "unit": "mg/dL",
    "reference_range": "0.70 - 1.30",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Blood Urea Nitrogen",
    "value": "17",
    "unit": "mg/dL",
    "reference_range": "7 - 20",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Sodium",
    "value": "132",
    "unit": "mmol/L",
    "reference_range": "135 - 145",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Potassium",
    "value": "4.9",
    "unit": "mmol/L",
    "reference_range": "3.5 - 5.1",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "C-Reactive Protein",
    "value": "3.3",
    "unit": "mg/L",
    "reference_range": "< 5.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "WBC",
    "value": "13.4",
    "unit": "x10³/µL",
    "reference_range": "4.0 - 11.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "4.74",
    "unit": "x10⁶/µL",
    "reference_range": "4.50 - 5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "13.9",
    "unit": "g/dL",
    "reference_range": "13.0 - 17.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "53.5",
    "unit": "%",
    "reference_range": "40.0 - 52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "74.1",
    "unit": "fL",
    "reference_range": "80.0 - 100.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "29.7",
    "unit": "pg",
    "reference_range": "27.0 - 33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "31.3",
    "unit": "g/dL",
    "ref
```

</details>

## `f0_105_docx_rx_docx` (synthetic_f0, docx, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 1/1 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_105_docx_rx_docx.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "prescription",
  "report_date": "2026-04-30",
  "labs": [],
  "medications": [
   {
    "name": "Neurobion injection",
    "dosage": "3 mL",
    "route": "IM",
    "frequency": "مرة يوميا",
    "duration": "continue",
    "instructions": null,
    "page": 1
   }
  ],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_105_docx_rx_docx",
  "document_id": "f0_105_docx_rx_docx",
  "extraction_method": "docx_text_llm",
  "document_type": "prescription",
  "language": null,
  "organization": "مركز الواحة للرعاية الأولية (تجريبي) / Test Oasis Primary Care Center (fictional)",
  "report_date": "2026-04-30",
  "report_date_original": "30/04/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "docx_text",
    "reason": "docx"
   }
  ],
  "labs": [],
  "medications": [
   {
    "name": "Neurobion injection",
    "dosage": "3 mL",
    "route": null,
    "frequency": "مرة يوميا",
    "duration": null,
    "instructions": null,
    "page": 1
   }
  ],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `f0_035_lab_ar_heic` (synthetic_f0, heic, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 7/7 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_035_lab_ar_heic.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-03-14",
  "labs": [
   {
    "test_name_raw": "فيتامين د",
    "value_raw": "٦٨٫٠",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "فيتامين ب12",
    "value_raw": "٨٠٨",
    "unit_raw": "pg/mL",
    "ref_range_raw": "200 - 900",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الفيريتين",
    "value_raw": "338",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "6.35",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< ٥٫٢",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الضار",
    "value_raw": "1.76",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 3.4",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول النافع",
    "value_raw": "١٫١٩",
    "unit_raw": "mmol/L",
    "ref_range_raw": "> ١٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الدهون الثلاثية",
    "value_raw": "1.60",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< ١٫٧",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_035_lab_ar_heic",
  "document_id": "f0_035_lab_ar_heic",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مركز الهلال التجريبي للتشخيص / Sample Crescent Diagnostics (fictional)",
  "report_date": "2026-03-14",
  "report_date_original": "14/03/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "فيتامين د",
    "value": "٦٨٫٠",
    "unit": "ng/mL",
    "reference_range": "30 - 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "فيتامين ب12",
    "value": "٨٠٨",
    "unit": "pg/mL",
    "reference_range": "200 - 900",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الفيريتين",
    "value": "338",
    "unit": "ng/mL",
    "reference_range": "30 - 400",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الكلي",
    "value": "6.35",
    "unit": "mmol/L",
    "reference_range": "< ٥٫٢",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الضار",
    "value": "1.76",
    "unit": "mmol/L",
    "reference_range": "< 3.4",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول النافع",
    "value": "١٫١٩",
    "unit": "mmol/L",
    "reference_range": "> ١٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الدهون الثلاثية",
    "value": "1.60",
    "unit": "mmol/L",
    "reference_range": "< ١٫٧",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `f0_037_lab_ar_heic` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 7/7 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_037_lab_ar_heic.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-03-26",
  "labs": [
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "4.42",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 5.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الضار",
    "value_raw": "٢٫١٣",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< ٣٫٤",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول النافع",
    "value_raw": "0.93",
    "unit_raw": "mmol/L",
    "ref_range_raw": "> 1.0",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "الدهون الثلاثية",
    "value_raw": "0.93",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< 1.7",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "5.1",
    "unit_raw": "mmol/L",
    "ref_range_raw": "٣٫٩ - ٥٫٦",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "ناقلة أمين الألانين",
    "value_raw": "١٧",
    "unit_raw": "U/L",
    "ref_range_raw": "7 - 56",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "ناقلة أمين الأسبارتات",
    "value_raw": "16",
    "unit_raw": "U/L",
    "ref_range_raw": "10 - 40",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_037_lab_ar_heic",
  "document_id": "f0_037_lab_ar_heic",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مركز الهلال التجريبي للتشخيص / Sample Crescent Diagnostics (fictional)",
  "report_date": "2026-03-26",
  "report_date_original": "2026-03-26 م (١٤٤٧/١٠/٠٧ هـ)",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "الكوليسترول الكلي",
    "value": "4.42",
    "unit": "mmol/L",
    "reference_range": "< 5.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الضار",
    "value": "٢٫١٣",
    "unit": "mmol/L",
    "reference_range": "< ٣٫٤",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول النافع",
    "value": "0.93",
    "unit": "mmol/L",
    "reference_range": "> 1.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الدهون الثلاثية",
    "value": "0.93",
    "unit": "mmol/L",
    "reference_range": "< 1.7",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "سكر الدم الصائم",
    "value": "5.1",
    "unit": "mmol/L",
    "reference_range": "٣٫٩ - ٥٫٦",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "ناقلة أمين الألانين",
    "value": "١٧",
    "unit": "U/L",
    "reference_range": "7 - 56",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "ناقلة أمين الأسبارتات",
    "value": "16",
    "unit": "U/L",
    "reference_range": "10 - 40",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `f0_038_lab_ar_heic` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/f0_038_lab_ar_heic.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-06-14",
  "labs": [
   {
    "test_name_raw": "كريات الدم البيضاء",
    "value_raw": "7.7",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0 - 11.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "كريات الدم الحمراء",
    "value_raw": "٥٫٦٣",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50 - 5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الهيموجلوبين",
    "value_raw": "14.6",
    "unit_raw": "g/dL",
    "ref_range_raw": "١٣٫٠ - ١٧٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الهيماتوكريت",
    "value_raw": "٤٤٫١",
    "unit_raw": "%",
    "ref_range_raw": "٤٠٫٠ - ٥٢٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "متوسط حجم الكرية",
    "value_raw": "٨٤٫٠",
    "unit_raw": "fL",
    "ref_range_raw": "٨٠٫٠ - ١٠٠٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "متوسط هيموجلوبين الكرية",
    "value_raw": "٢٩٫٩",
    "unit_raw": "pg",
    "ref_range_raw": "27.0 - 33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "متوسط تركيز هيموجلوبين الكرية",
    "value_raw": "35.0",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0 - 36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "عرض توزيع كريات الدم الحمراء",
    "value_raw": "14.0",
    "unit_raw": "%",
    "ref_range_raw": "١١٫٥ - ١٤٫٥",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الصفائح الدموية",
    "value_raw": "243",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150 - 400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "العدلات %",
    "value_raw": "59.2",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 75.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الخلايا اللمفاوية %",
    "value_raw": "٤١٫٠",
    "unit_raw": "%",
    "ref_range_raw": "20.0 - 45.0",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "f0_038_lab_ar_heic",
  "document_id": "f0_038_lab_ar_heic",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مركز الهلال التجريبي للتشخيص / Sample Crescent Diagnostics (fictional)",
  "report_date": "2026-06-14",
  "report_date_original": "٢٠٢٦-٠٦-١٤",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "كريات الدم البيضاء",
    "value": "7.7",
    "unit": "x10³/µL",
    "reference_range": "4.0 - 11.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "كريات الدم الحمراء",
    "value": "٥٫٦٣",
    "unit": "x10⁶/µL",
    "reference_range": "4.50 - 5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الهيموجلوبين",
    "value": "14.6",
    "unit": "g/dL",
    "reference_range": "١٣٫٠ - ١٧٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الهيماتوكريت",
    "value": "٤٤٫١",
    "unit": "%",
    "reference_range": "٤٠٫٠ - ٥٢٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "متوسط حجم الكرية",
    "value": "٨٤٫٠",
    "unit": "fL",
    "reference_range": "٨٠٫٠ - ١٠٠٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "متوسط هيموجلوبين الكرية",
    "value": "٢٩٫٩",
    "unit": "pg",
    "reference_range": "27.0 - 33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "متوسط تركيز هيموجلوبين الكرية",
    "value": "35.0",
    "unit": "g/dL",
    "reference_range": "32.0 - 36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "عرض توزيع كريات الدم الحمراء",
    "value": "14.0",
    "unit": "%",
    "reference_range": "١١٫٥ - ١٤٫٥",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الصفائح الدموية",
    "value": "243",
    "unit": "x10³/µL",
    "reference_range": "150 - 400",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "العدلات %",
    "value": "59.2",
    "unit": "%",
    "reference_range": "40.0 - 75.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الخلايا اللمفاوية %",
    "value": "٤١٫٠",
    "unit": "%",
    "reference_range": "20.0 - 45.0",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `heic_02_f0_021_lab_ar_photo_o3` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 6/6 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_02_f0_021_lab_ar_photo_o3.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-05-30",
  "labs": [
   {
    "test_name_raw": "البروتين التفاعلي سي",
    "value_raw": "٣٫٣",
    "unit_raw": "mg/L",
    "ref_range_raw": "< ٥٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكرياتينين",
    "value_raw": "1.21",
    "unit_raw": "mg/dL",
    "ref_range_raw": "٠٫٧٠ - ١٫٣٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "اليوريا",
    "value_raw": "10",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7 - 20",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الصوديوم",
    "value_raw": "١٤١",
    "unit_raw": "mmol/L",
    "ref_range_raw": "١٣٥ - ١٤٥",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "البوتاسيوم",
    "value_raw": "5.7",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5 - 5.1",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "٦٫٠",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.9 - 5.6",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_02_f0_021_lab_ar_photo_o3",
  "document_id": "heic_02_f0_021_lab_ar_photo_o3",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مختبر الواحة التجريبي / Test Oasis Clinical Lab (fictional)",
  "report_date": "2026-05-30",
  "report_date_original": "٣٠/٠٥/٢٠٢٦",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "البروتين التفاعلي سي",
    "value": "٣٫٣",
    "unit": "mg/L",
    "reference_range": "< ٥٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكرياتينين",
    "value": "1.21",
    "unit": "mg/dL",
    "reference_range": "٠٫٧٠ - ١٫٣٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "اليوريا",
    "value": "10",
    "unit": "mg/dL",
    "reference_range": "7 - 20",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الصوديوم",
    "value": "١٤١",
    "unit": "mmol/L",
    "reference_range": "١٣٥ - ١٤٥",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "البوتاسيوم",
    "value": "5.7",
    "unit": "mmol/L",
    "reference_range": "3.5 - 5.1",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "سكر الدم الصائم",
    "value": "٦٫٠",
    "unit": "mmol/L",
    "reference_range": "3.9 - 5.6",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `heic_03_f0_030_lab_ar_photo_o6` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 7/7 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_03_f0_030_lab_ar_photo_o6.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-02-13",
  "labs": [
   {
    "test_name_raw": "ناقلة أمين الألانين",
    "value_raw": "٢٥",
    "unit_raw": "U/L",
    "ref_range_raw": "7 - 56",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "ناقلة أمين الأسبارتات",
    "value_raw": "35",
    "unit_raw": "U/L",
    "ref_range_raw": "١٠ - ٤٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الفوسفاتاز القلوي",
    "value_raw": "82",
    "unit_raw": "U/L",
    "ref_range_raw": "٤٤ - ١٤٧",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "البيليروبين الكلي",
    "value_raw": "٠٫٧",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.1 - 1.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الألبومين",
    "value_raw": "5.4",
    "unit_raw": "g/dL",
    "ref_range_raw": "3.5 - 5.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "البروتين التفاعلي سي",
    "value_raw": "٣٫٢",
    "unit_raw": "mg/L",
    "ref_range_raw": "< ٥٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "٤٫٧٢",
    "unit_raw": "mmol/L",
    "ref_range_raw": "< ٥٫٢",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_03_f0_030_lab_ar_photo_o6",
  "document_id": "heic_03_f0_030_lab_ar_photo_o6",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مختبر مستشفى النخلة الافتراضي / Mock Palm Hospital Laboratory (fictional)",
  "report_date": "2026-02-13",
  "report_date_original": "٢٠٢٦-٠٢-١٣",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "ناقلة أمين الألانين",
    "value": "٢٥",
    "unit": "U/L",
    "reference_range": "7 - 56",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "ناقلة أمين الأسبارتات",
    "value": "35",
    "unit": "U/L",
    "reference_range": "١٠ - ٤٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الفوسفاتاز القلوي",
    "value": "82",
    "unit": "U/L",
    "reference_range": "٤٤ - ١٤٧",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "البيليروبين الكلي",
    "value": "٠٫٧",
    "unit": "mg/dL",
    "reference_range": "0.1 - 1.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الألبومين",
    "value": "5.4",
    "unit": "g/dL",
    "reference_range": "3.5 - 5.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "البروتين التفاعلي سي",
    "value": "٣٫٢",
    "unit": "mg/L",
    "reference_range": "< ٥٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الكلي",
    "value": "٤٫٧٢",
    "unit": "mmol/L",
    "reference_range": "< ٥٫٢",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `heic_07_f0_027_lab_ar_photo_o6` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 7/7 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_07_f0_027_lab_ar_photo_o6.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-10-09",
  "labs": [
   {
    "test_name_raw": "فيتامين د",
    "value_raw": "78.1",
    "unit_raw": "ng/mL",
    "ref_range_raw": "٣٠ - ١٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "فيتامين ب12",
    "value_raw": "٥٠٤",
    "unit_raw": "pg/mL",
    "ref_range_raw": "٢٠٠ - ٩٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الفيريتين",
    "value_raw": "٢٤٦",
    "unit_raw": "ng/mL",
    "ref_range_raw": "٣٠ - ٤٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الهرمون المنبه للغدة الدرقية",
    "value_raw": "١٫١٤",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 - 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الثيروكسين الحر",
    "value_raw": "١٫٣٠",
    "unit_raw": "ng/dL",
    "ref_range_raw": "٠٫٨٠ - ١٫٨٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "ثلاثي يود الثيرونين الحر",
    "value_raw": "٢٫٩",
    "unit_raw": "pg/mL",
    "ref_range_raw": "٢٫٣ - ٤٫٢",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "١٥٠",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_07_f0_027_lab_ar_photo_o6",
  "document_id": "heic_07_f0_027_lab_ar_photo_o6",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مختبر الواحة التجريبي / Test Oasis Clinical Lab (fictional)",
  "report_date": "2026-10-09",
  "report_date_original": "9 October 2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "فيتامين د",
    "value": "78.1",
    "unit": "ng/mL",
    "reference_range": "٣٠ - ١٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "فيتامين ب12",
    "value": "٥٠٤",
    "unit": "pg/mL",
    "reference_range": "٢٠٠ - ٩٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الفيريتين",
    "value": "٢٤٦",
    "unit": "ng/mL",
    "reference_range": "٣٠ - ٤٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الهرمون المنبه للغدة الدرقية",
    "value": "١٫١٤",
    "unit": "µIU/mL",
    "reference_range": "0.40 - 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الثيروكسين الحر",
    "value": "١٫٣٠",
    "unit": "ng/dL",
    "reference_range": "٠٫٨٠ - ١٫٨٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "ثلاثي يود الثيرونين الحر",
    "value": "٢٫٩",
    "unit": "pg/mL",
    "reference_range": "٢٫٣ - ٤٫٢",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الكلي",
    "value": "١٥٠",
    "unit": "mg/dL",
    "reference_range": "< 200",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `heic_09_f0_025_lab_ar_photo_o1` (synthetic_f0, heic, ar)

silent error: **False** · wrong/invented values: 0 · labs matched 7/7 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_09_f0_025_lab_ar_photo_o1.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "١٢٢",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الضار",
    "value_raw": "١٤٠",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ١٣٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول النافع",
    "value_raw": "75",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الدهون الثلاثية",
    "value_raw": "٨٧",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ١٥٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "107",
    "unit_raw": "mg/dL",
    "ref_range_raw": "70 - 100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "السكر التراكمي",
    "value_raw": "٤٫٧",
    "unit_raw": "%",
    "ref_range_raw": "٤٫٠ - ٥٫٦",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكرياتينين",
    "value_raw": "١٫١٠",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 - 1.30",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_09_f0_025_lab_ar_photo_o1",
  "document_id": "heic_09_f0_025_lab_ar_photo_o1",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "مختبر الوادي النموذجي (تجريبي) / Demo Valley Medical Laboratory (fictional)",
  "report_date": null,
  "report_date_original": "١٤٤٧/١٠/١٨ هـ",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "الكوليسترول الكلي",
    "value": "١٢٢",
    "unit": "mg/dL",
    "reference_range": "< 200",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الضار",
    "value": "١٤٠",
    "unit": "mg/dL",
    "reference_range": "< ١٣٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول النافع",
    "value": "75",
    "unit": "mg/dL",
    "reference_range": "> 40",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الدهون الثلاثية",
    "value": "٨٧",
    "unit": "mg/dL",
    "reference_range": "< ١٥٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "سكر الدم الصائم",
    "value": "107",
    "unit": "mg/dL",
    "reference_range": "70 - 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "السكر التراكمي",
    "value": "٤٫٧",
    "unit": "%",
    "reference_range": "٤٫٠ - ٥٫٦",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكرياتينين",
    "value": "١٫١٠",
    "unit": "mg/dL",
    "reference_range": "0.70 - 1.30",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": [
   "report_date_hijri_not_converted"
  ]
 }
}
```

</details>

## `heic_11_15_photo_en_o6` (synthetic_f0, heic, en)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_11_15_photo_en_o6.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-02-03",
  "labs": [
   {
    "test_name_raw": "WBC",
    "value_raw": "4.7",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0 - 11.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "5.62",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50 - 5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "14.1",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0 - 17.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "49.2",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "82.3",
    "unit_raw": "fL",
    "ref_range_raw": "80.0 - 100.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "32.0",
    "unit_raw": "pg",
    "ref_range_raw": "27.0 - 33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "33.2",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0 - 36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "13.2",
    "unit_raw": "%",
    "ref_range_raw": "11.5 - 14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "177",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150 - 400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "31.7",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 75.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "38.7",
    "unit_raw": "%",
    "ref_range_raw": "20.0 - 45.0",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "heic_11_15_photo_en_o6",
  "document_id": "heic_11_15_photo_en_o6",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": null,
  "organization": "Demo Valley Medical Laboratory (fictional)",
  "report_date": "2026-02-03",
  "report_date_original": "03 Feb 2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [
   {
    "test_name": "WBC",
    "value": "4.7",
    "unit": "x10³/µL",
    "reference_range": "4.0 - 11.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "5.62",
    "unit": "x10⁶/µL",
    "reference_range": "4.50 - 5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "14.1",
    "unit": "g/dL",
    "reference_range": "13.0 - 17.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "49.2",
    "unit": "%",
    "reference_range": "40.0 - 52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "82.3",
    "unit": "fL",
    "reference_range": "80.0 - 100.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "32.0",
    "unit": "pg",
    "reference_range": "27.0 - 33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "33.2",
    "unit": "g/dL",
    "reference_range": "32.0 - 36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "13.2",
    "unit": "%",
    "reference_range": "11.5 - 14.5",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "177",
    "unit": "x10³/µL",
    "reference_range": "150 - 400",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Neutrophils %",
    "value": "31.7",
    "unit": "%",
    "reference_range": "40.0 - 75.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Lymphocytes %",
    "value": "38.7",
    "unit": "%",
    "reference_range": "20.0 - 45.0",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": []
 }
}
```

</details>

## `heic_16_f0_065_sick_leave_scanned_pdf_o8` (synthetic_f0, heic, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_16_f0_065_sick_leave_scanned_pdf_o8.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "other",
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_16_f0_065_sick_leave_scanned_pdf_o8",
  "document_id": "heic_16_f0_065_sick_leave_scanned_pdf_o8",
  "extraction_method": "vision_llm",
  "document_type": "other",
  "language": null,
  "organization": "مركز الهلال الطبي التجريبي / Sample Crescent Medical Center (fictional)",
  "report_date": null,
  "report_date_original": "١٤٤٧/١٠/٢٩ هـ",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "document_type_other"
  ],
  "warnings": [
   "report_date_hijri_not_converted"
  ]
 }
}
```

</details>

## `heic_18_f0_068_sick_leave_photo_o3` (synthetic_f0, heic, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_18_f0_068_sick_leave_photo_o3.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "other",
  "report_date": null,
  "labs": [],
  "medications": [],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_18_f0_068_sick_leave_photo_o3",
  "document_id": "heic_18_f0_068_sick_leave_photo_o3",
  "extraction_method": "vision_llm",
  "document_type": "other",
  "language": null,
  "organization": "مركز الهلال الطبي التجريبي / Sample Crescent Medical Center (fictional)",
  "report_date": null,
  "report_date_original": "١٤٤٧/٠٩/٠٧ هـ",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "document_type_other"
  ],
  "warnings": [
   "report_date_hijri_not_converted"
  ]
 }
}
```

</details>

## `heic_24_f0_053_rx_scanned_pdf_o8` (synthetic_f0, heic, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 2/2 · needs_review: True · error: None

Thumbnail: `data/runs/20261203-174134-mock-truth-v1/thumbs/heic_24_f0_053_rx_scanned_pdf_o8.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "prescription",
  "report_date": null,
  "labs": [],
  "medications": [
   {
    "name": "Lantus (Insulin glargine)",
    "dosage": "100 units/mL",
    "route": "تحت الجلد",
    "frequency": "مرة يوميا",
    "duration": null,
    "instructions": "shake well",
    "page": 1
   },
   {
    "name": "Lantus (Insulin glargine)",
    "dosage": "100 units/mL",
    "route": "تحت الجلد",
    "frequency": "OD",
    "duration": null,
    "instructions": null,
    "page": 1
   }
  ],
  "expected": {}
 },
 "actual": {
  "status": "success",
  "request_id": "heic_24_f0_053_rx_scanned_pdf_o8",
  "document_id": "heic_24_f0_053_rx_scanned_pdf_o8",
  "extraction_method": "vision_llm",
  "document_type": "prescription",
  "language": null,
  "organization": "مركز الهلال الطبي التجريبي / Sample Crescent Medical Center (fictional)",
  "report_date": null,
  "report_date_original": "١٤٤٧/١٢/١٤ هـ",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "image_input"
   }
  ],
  "labs": [],
  "medications": [
   {
    "name": "Lantus (Insulin glargine)",
    "dosage": "100 units/mL",
    "route": null,
    "frequency": "مرة يوميا",
    "duration": null,
    "instructions": null,
    "page": 1
   },
   {
    "name": "Lantus (Insulin glargine)",
    "dosage": "100 units/mL",
    "route": null,
    "frequency": "OD",
    "duration": null,
    "instructions": null,
    "page": 1
   }
  ],
  "needs_review": true,
  "review_reasons": [
   "mock_provider"
  ],
  "warnings": [
   "report_date_hijri_not_converted"
  ]
 }
}
```

</details>

