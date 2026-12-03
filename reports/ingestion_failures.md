# Ingestion failures — 20 worst documents (2026-12-03 17:13 UTC)

**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers test the pipeline and the scorer, they are NOT model results.**

## `f0_127_negative_negative` (synthetic_f0, other, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: legacy_doc_unsupported

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/f0_127_negative_negative.png`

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

## `f0_126_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: encrypted_document

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/f0_126_negative_negative.png`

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

## `f0_129_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: too_many_pages

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/f0_129_negative_negative.png`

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

## `f0_128_negative_negative` (synthetic_f0, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 0/0 (+0 extra) · meds matched 0/0 · needs_review: False · error: empty_file

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/f0_128_negative_negative.png`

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

## `01_digital_en` (synthetic, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/01_digital_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "WBC",
    "value_raw": "13.8",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0-11.0",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "5.42",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50-5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "14.2",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0-17.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "46.5",
    "unit_raw": "%",
    "ref_range_raw": "40.0-52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "94.3",
    "unit_raw": "fL",
    "ref_range_raw": "80.0-100.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "31.0",
    "unit_raw": "pg",
    "ref_range_raw": "27.0-33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "32.7",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0-36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "12.8",
    "unit_raw": "%",
    "ref_range_raw": "11.5-14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "115",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150-400",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "45.6",
    "unit_raw": "%",
    "ref_range_raw": "40.0-75.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "26.8",
    "unit_raw": "%",
    "ref_range_raw": "20.0-45.0",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "01_digital_en",
  "document_id": "01_digital_en",
  "extraction_method": "pdf_text_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": null,
  "report_date_original": "05/03/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "pdf_text",
    "reason": "text_layer_ok"
   }
  ],
  "labs": [
   {
    "test_name": "WBC",
    "value": "13.8",
    "unit": "x10³/µL",
    "reference_range": "4.0-11.0",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "5.42",
    "unit": "x10⁶/µL",
    "reference_range": "4.50-5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "14.2",
    "unit": "g/dL",
    "reference_range": "13.0-17.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "46.5",
    "unit": "%",
    "reference_range": "40.0-52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "94.3",
    "unit": "fL",
    "reference_range": "80.0-100.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "31.0",
    "unit": "pg",
    "reference_range": "27.0-33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "32.7",
    "unit": "g/dL",
    "reference_range": "32.0-36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "12.8",
    "unit": "%",
    "reference_range": "11.5-14.5",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "115",
    "unit": "x10³/µL",
    "reference_range": "150-400",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "Neutrophils %",
    "value": "45.6",
    "unit": "%",
    "reference_range": "40.0-75.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Lymphocytes %",
    "value": "26.8",
    "unit": "%",
    "reference_range": "20.0-45.0",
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

## `17_photo_en` (synthetic, photo, en)

silent error: **False** · wrong/invented values: 0 · labs matched 4/4 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/17_photo_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "Total Cholesterol",
    "value_raw": "156",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "LDL Cholesterol",
    "value_raw": "109",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 130",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "23",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "141",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "17_photo_en",
  "document_id": "17_photo_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": null,
  "report_date_original": "02/02/2026",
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
    "test_name": "Total Cholesterol",
    "value": "156",
    "unit": "mg/dL",
    "reference_range": "< 200",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "LDL Cholesterol",
    "value": "109",
    "unit": "mg/dL",
    "reference_range": "< 130",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HDL Cholesterol",
    "value": "23",
    "unit": "mg/dL",
    "reference_range": "> 40",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "Triglycerides",
    "value": "141",
    "unit": "mg/dL",
    "reference_range": "< 150",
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

## `11_scanned_en` (synthetic, scanned_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 4/4 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/11_scanned_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-04-15",
  "labs": [
   {
    "test_name_raw": "Total Cholesterol",
    "value_raw": "103",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "LDL Cholesterol",
    "value_raw": "95",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 130",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "28",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": "*",
    "page": 1
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "134",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "11_scanned_en",
  "document_id": "11_scanned_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": "2026-04-15",
  "report_date_original": "15-04-2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "no_text_layer"
   }
  ],
  "labs": [
   {
    "test_name": "Total Cholesterol",
    "value": "103",
    "unit": "mg/dL",
    "reference_range": "< 200",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "LDL Cholesterol",
    "value": "95",
    "unit": "mg/dL",
    "reference_range": "< 130",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HDL Cholesterol",
    "value": "28",
    "unit": "mg/dL",
    "reference_range": "> 40",
    "flag": "*",
    "page": 1
   },
   {
    "test_name": "Triglycerides",
    "value": "134",
    "unit": "mg/dL",
    "reference_range": "< 150",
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

## `09_digital_ar_en` (synthetic, native_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 9/9 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/09_digital_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-02-23",
  "labs": [
   {
    "test_name_raw": "Creatinine",
    "value_raw": "0.94",
    "unit_raw": "mg/dL",
    "ref_range_raw": "٠٫٧٠-١٫٣٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "5",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7-20",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "الصوديوم",
    "value_raw": "142",
    "unit_raw": "mmol/L",
    "ref_range_raw": "١٣٥-١٤٥",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "5.8",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5-5.1",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "ناقلة أمين الألانين",
    "value_raw": "18",
    "unit_raw": "U/L",
    "ref_range_raw": "7-56",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "AST (SGOT)",
    "value_raw": "13",
    "unit_raw": "U/L",
    "ref_range_raw": "10-40",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Alkaline Phosphatase",
    "value_raw": "٣٨",
    "unit_raw": "U/L",
    "ref_range_raw": "44-147",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Total Bilirubin",
    "value_raw": "1.1",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.1-1.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الألبومين",
    "value_raw": "5.2",
    "unit_raw": "g/dL",
    "ref_range_raw": "3.5-5.0",
    "flag_printed": "H",
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "09_digital_ar_en",
  "document_id": "09_digital_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-02-23",
  "report_date_original": "23/02/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "reversed_arabic_words"
   }
  ],
  "labs": [
   {
    "test_name": "Creatinine",
    "value": "0.94",
    "unit": "mg/dL",
    "reference_range": "٠٫٧٠-١٫٣٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Blood Urea Nitrogen",
    "value": "5",
    "unit": "mg/dL",
    "reference_range": "7-20",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "الصوديوم",
    "value": "142",
    "unit": "mmol/L",
    "reference_range": "١٣٥-١٤٥",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Potassium",
    "value": "5.8",
    "unit": "mmol/L",
    "reference_range": "3.5-5.1",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "ناقلة أمين الألانين",
    "value": "18",
    "unit": "U/L",
    "reference_range": "7-56",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "AST (SGOT)",
    "value": "13",
    "unit": "U/L",
    "reference_range": "10-40",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Alkaline Phosphatase",
    "value": "٣٨",
    "unit": "U/L",
    "reference_range": "44-147",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "Total Bilirubin",
    "value": "1.1",
    "unit": "mg/dL",
    "reference_range": "0.1-1.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الألبومين",
    "value": "5.2",
    "unit": "g/dL",
    "reference_range": "3.5-5.0",
    "flag": "H",
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "text_layer_garbled_fallback_to_vision"
  ],
  "warnings": []
 }
}
```

</details>

## `10_scanned_en` (synthetic, scanned_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/10_scanned_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "WBC",
    "value_raw": "5.3",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0-11.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "5.47",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50-5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "13.5",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0-17.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "44.2",
    "unit_raw": "%",
    "ref_range_raw": "40.0-52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "91.4",
    "unit_raw": "fL",
    "ref_range_raw": "80.0-100.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "32.3",
    "unit_raw": "pg",
    "ref_range_raw": "27.0-33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "34.0",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0-36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "12.3",
    "unit_raw": "%",
    "ref_range_raw": "11.5-14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "365",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150-400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "34.1",
    "unit_raw": "%",
    "ref_range_raw": "40.0-75.0",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "30.0",
    "unit_raw": "%",
    "ref_range_raw": "20.0-45.0",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "10_scanned_en",
  "document_id": "10_scanned_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": null,
  "report_date_original": "11/09/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "no_text_layer"
   }
  ],
  "labs": [
   {
    "test_name": "WBC",
    "value": "5.3",
    "unit": "x10³/µL",
    "reference_range": "4.0-11.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "5.47",
    "unit": "x10⁶/µL",
    "reference_range": "4.50-5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "13.5",
    "unit": "g/dL",
    "reference_range": "13.0-17.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "44.2",
    "unit": "%",
    "reference_range": "40.0-52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "91.4",
    "unit": "fL",
    "reference_range": "80.0-100.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "32.3",
    "unit": "pg",
    "reference_range": "27.0-33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "34.0",
    "unit": "g/dL",
    "reference_range": "32.0-36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "12.3",
    "unit": "%",
    "reference_range": "11.5-14.5",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "365",
    "unit": "x10³/µL",
    "reference_range": "150-400",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Neutrophils %",
    "value": "34.1",
    "unit": "%",
    "reference_range": "40.0-75.0",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "Lymphocytes %",
    "value": "30.0",
    "unit": "%",
    "reference_range": "20.0-45.0",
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

## `08_digital_ar_en` (synthetic, native_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 6/6 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/08_digital_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-09-13",
  "labs": [
   {
    "test_name_raw": "الهرمون المنبه للغدة الدرقية",
    "value_raw": "1.83",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 – 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T4",
    "value_raw": "1.09",
    "unit_raw": "ng/dL",
    "ref_range_raw": "٠٫٨٠ – ١٫٨٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T3",
    "value_raw": "3.5",
    "unit_raw": "pg/mL",
    "ref_range_raw": "2.3 – 4.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "فيتامين د",
    "value_raw": "86.8",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 – 100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Vitamin B12",
    "value_raw": "369",
    "unit_raw": "pg/mL",
    "ref_range_raw": "200 – 900",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Ferritin",
    "value_raw": "١٢",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 – 400",
    "flag_printed": "*",
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "08_digital_ar_en",
  "document_id": "08_digital_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-09-13",
  "report_date_original": "13/09/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "reversed_arabic_words"
   }
  ],
  "labs": [
   {
    "test_name": "الهرمون المنبه للغدة الدرقية",
    "value": "1.83",
    "unit": "µIU/mL",
    "reference_range": "0.40 – 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T4",
    "value": "1.09",
    "unit": "ng/dL",
    "reference_range": "٠٫٨٠ – ١٫٨٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T3",
    "value": "3.5",
    "unit": "pg/mL",
    "reference_range": "2.3 – 4.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "فيتامين د",
    "value": "86.8",
    "unit": "ng/mL",
    "reference_range": "30 – 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Vitamin B12",
    "value": "369",
    "unit": "pg/mL",
    "reference_range": "200 – 900",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Ferritin",
    "value": "١٢",
    "unit": "ng/mL",
    "reference_range": "30 – 400",
    "flag": "*",
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "text_layer_garbled_fallback_to_vision"
  ],
  "warnings": []
 }
}
```

</details>

## `22_multipage_en` (synthetic, scanned_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 21/21 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/22_multipage_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-08-21",
  "labs": [
   {
    "test_name_raw": "WBC",
    "value_raw": "5.2",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0 - 11.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "5.17",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50 - 5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "18.2",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0 - 17.0",
    "flag_printed": "*",
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "48.8",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "103.5",
    "unit_raw": "fL",
    "ref_range_raw": "80.0 - 100.0",
    "flag_printed": "*",
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "30.1",
    "unit_raw": "pg",
    "ref_range_raw": "27.0 - 33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "33.4",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0 - 36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "12.6",
    "unit_raw": "%",
    "ref_range_raw": "11.5 - 14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "220",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150 - 400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "36.3",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 75.0",
    "flag_printed": "*",
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "37.3",
    "unit_raw": "%",
    "ref_range_raw": "20.0 - 45.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Total Cholesterol",
    "value_raw": "311",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": "*",
    "page": 2
   },
   {
    "test_name_raw": "LDL Cholesterol",
    "value_raw": "73",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 130",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "43",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "89",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Fasting Blood Glucose",
    "value_raw": "84",
    "unit_raw": "mg/dL",
    "ref_range_raw": "70 - 100",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "HbA1c",
    "value_raw": "5.0",
    "unit_raw": "%",
    "ref_range_raw": "4.0 - 5.6",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Creatinine",
    "value_raw": "0.85",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 - 1.30",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "5",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7 - 20",
    "flag_printed": "*",
    "page": 2
   },
   {
    "test_name_raw": "Sodium",
    "value_raw": "131",
    "unit_raw": "mmol/L",
    "ref_range_raw": "135 - 145",
    "flag_printed": "*",
    "page": 2
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "3.8",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5 - 5.1",
    "flag_printed": null,
    "page": 2
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "22_multipage_en",
  "document_id": "22_multipage_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": "2026-08-21",
  "report_date_original": "21/08/2026",
  "pages_processed": 2,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "no_text_layer"
   },
   {
    "page": 2,
    "branch": "vision",
    "reason": "no_text_layer"
   }
  ],
  "labs": [
   {
    "test_name": "WBC",
    "value": "5.2",
    "unit": "x10³/µL",
    "reference_range": "4.0 - 11.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "5.17",
    "unit": "x10⁶/µL",
    "reference_range": "4.50 - 5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "18.2",
    "unit": "g/dL",
    "reference_range": "13.0 - 17.0",
    "flag": "*",
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "48.8",
    "unit": "%",
    "reference_range": "40.0 - 52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "103.5",
    "unit": "fL",
    "reference_range": "80.0 - 100.0",
    "flag": "*",
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "30.1",
    "unit": "pg",
    "reference_range": "27.0 - 33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "33.4",
    "unit": "g/dL",
    "reference_range": "32.0 - 36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "12.6",
    "unit": "%",
    "reference_range": "11.5 - 14.5",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "220",
    "unit": "x10³/µL",
    "reference_range": "150 - 400",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Neutrophils %",
    "value": "36.3",
    "unit": "%",
    "reference_range": "40.0 - 75.0",
    "flag": "*",
    "page": 1
   },
   {
    "test_name": "Lymphocytes %",
    "value": "37.3",
    "unit": "%",
    "reference_range": "20.0 - 45.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Total Cholesterol",
    "value": "311",
    "unit": "mg/dL",
    "reference_range": "< 200",
    "flag": "*",
    "page": 2
   },
   {
    "tes
```

</details>

## `24_text_heavy_en` (synthetic, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 2/2 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/24_text_heavy_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "radiology_report",
  "report_date": "2026-09-24",
  "labs": [
   {
    "test_name_raw": "Creatinine",
    "value_raw": "1.52",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70-1.30",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "eGFR",
    "value_raw": "104",
    "unit_raw": "mL/min/1.73m²",
    "ref_range_raw": null,
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "24_text_heavy_en",
  "document_id": "24_text_heavy_en",
  "extraction_method": "pdf_text_llm",
  "document_type": "radiology_report",
  "language": "en",
  "organization": null,
  "report_date": "2026-09-24",
  "report_date_original": "24-09-2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "pdf_text",
    "reason": "text_layer_ok"
   }
  ],
  "labs": [
   {
    "test_name": "Creatinine",
    "value": "1.52",
    "unit": "mg/dL",
    "reference_range": "0.70-1.30",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "eGFR",
    "value": "104",
    "unit": "mL/min/1.73m²",
    "reference_range": null,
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

## `18_photo_en` (synthetic, photo, en)

silent error: **False** · wrong/invented values: 0 · labs matched 3/3 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/18_photo_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-01-29",
  "labs": [
   {
    "test_name_raw": "25-OH Vitamin D",
    "value_raw": "49.0",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Vitamin B12",
    "value_raw": "518",
    "unit_raw": "pg/mL",
    "ref_range_raw": "200 - 900",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Ferritin",
    "value_raw": "139",
    "unit_raw": "ng/mL",
    "ref_range_raw": "30 - 400",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "18_photo_en",
  "document_id": "18_photo_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": "2026-01-29",
  "report_date_original": "29/01/2026",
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
    "test_name": "25-OH Vitamin D",
    "value": "49.0",
    "unit": "ng/mL",
    "reference_range": "30 - 100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Vitamin B12",
    "value": "518",
    "unit": "pg/mL",
    "reference_range": "200 - 900",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Ferritin",
    "value": "139",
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

## `15_photo_en` (synthetic, photo, en)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/15_photo_en.png`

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
  "request_id": "15_photo_en",
  "document_id": "15_photo_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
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

## `20_multipage_en` (synthetic, native_pdf, en)

silent error: **False** · wrong/invented values: 0 · labs matched 24/24 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/20_multipage_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-07-24",
  "labs": [
   {
    "test_name_raw": "WBC",
    "value_raw": "13.4",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "4.0-11.0",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "5.72",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50-5.90",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "15.0",
    "unit_raw": "g/dL",
    "ref_range_raw": "13.0-17.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Hematocrit",
    "value_raw": "39.0",
    "unit_raw": "%",
    "ref_range_raw": "40.0-52.0",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "MCV",
    "value_raw": "109.6",
    "unit_raw": "fL",
    "ref_range_raw": "80.0-100.0",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "29.0",
    "unit_raw": "pg",
    "ref_range_raw": "27.0-33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "32.7",
    "unit_raw": "g/dL",
    "ref_range_raw": "32.0-36.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "13.9",
    "unit_raw": "%",
    "ref_range_raw": "11.5-14.5",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "343",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "150-400",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "55.5",
    "unit_raw": "%",
    "ref_range_raw": "40.0-75.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "35.9",
    "unit_raw": "%",
    "ref_range_raw": "20.0-45.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Total Cholesterol",
    "value_raw": "179",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 200",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "LDL Cholesterol",
    "value_raw": "115",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 130",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "56",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "81",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Creatinine",
    "value_raw": "1.10",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70-1.30",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "11",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7-20",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Sodium",
    "value_raw": "143",
    "unit_raw": "mmol/L",
    "ref_range_raw": "135-145",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "4.2",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5-5.1",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "ALT (SGPT)",
    "value_raw": "49",
    "unit_raw": "U/L",
    "ref_range_raw": "7-56",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "AST (SGOT)",
    "value_raw": "29",
    "unit_raw": "U/L",
    "ref_range_raw": "10-40",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Alkaline Phosphatase",
    "value_raw": "66",
    "unit_raw": "U/L",
    "ref_range_raw": "44-147",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Total Bilirubin",
    "value_raw": "0.9",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.1-1.2",
    "flag_printed": null,
    "page": 2
   },
   {
    "test_name_raw": "Albumin",
    "value_raw": "4.1",
    "unit_raw": "g/dL",
    "ref_range_raw": "3.5-5.0",
    "flag_printed": null,
    "page": 2
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "20_multipage_en",
  "document_id": "20_multipage_en",
  "extraction_method": "pdf_text_llm",
  "document_type": "laboratory_report",
  "language": "en",
  "organization": null,
  "report_date": "2026-07-24",
  "report_date_original": "24/07/2026",
  "pages_processed": 3,
  "routes": [
   {
    "page": 1,
    "branch": "pdf_text",
    "reason": "text_layer_ok"
   },
   {
    "page": 2,
    "branch": "pdf_text",
    "reason": "text_layer_ok"
   },
   {
    "page": 3,
    "branch": "skipped",
    "reason": "blank_page"
   }
  ],
  "labs": [
   {
    "test_name": "WBC",
    "value": "13.4",
    "unit": "x10³/µL",
    "reference_range": "4.0-11.0",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "5.72",
    "unit": "x10⁶/µL",
    "reference_range": "4.50-5.90",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "15.0",
    "unit": "g/dL",
    "reference_range": "13.0-17.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Hematocrit",
    "value": "39.0",
    "unit": "%",
    "reference_range": "40.0-52.0",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "MCV",
    "value": "109.6",
    "unit": "fL",
    "reference_range": "80.0-100.0",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "29.0",
    "unit": "pg",
    "reference_range": "27.0-33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "32.7",
    "unit": "g/dL",
    "reference_range": "32.0-36.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "13.9",
    "unit": "%",
    "reference_range": "11.5-14.5",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "343",
    "unit": "x10³/µL",
    "ref
```

</details>

## `12_scanned_ar_en` (synthetic, scanned_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 4/4 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/12_scanned_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-09-16",
  "labs": [
   {
    "test_name_raw": "الكرياتينين",
    "value_raw": "0.54",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.70 – 1.30",
    "flag_printed": "L",
    "page": 1
   },
   {
    "test_name_raw": "Blood Urea Nitrogen",
    "value_raw": "14",
    "unit_raw": "mg/dL",
    "ref_range_raw": "7 – 20",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الصوديوم",
    "value_raw": "146",
    "unit_raw": "mmol/L",
    "ref_range_raw": "135 – 145",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "Potassium",
    "value_raw": "3.1",
    "unit_raw": "mmol/L",
    "ref_range_raw": "3.5 – 5.1",
    "flag_printed": "L",
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "12_scanned_ar_en",
  "document_id": "12_scanned_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-09-16",
  "report_date_original": "16/09/2026",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "no_text_layer"
   }
  ],
  "labs": [
   {
    "test_name": "الكرياتينين",
    "value": "0.54",
    "unit": "mg/dL",
    "reference_range": "0.70 – 1.30",
    "flag": "L",
    "page": 1
   },
   {
    "test_name": "Blood Urea Nitrogen",
    "value": "14",
    "unit": "mg/dL",
    "reference_range": "7 – 20",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الصوديوم",
    "value": "146",
    "unit": "mmol/L",
    "reference_range": "135 – 145",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "Potassium",
    "value": "3.1",
    "unit": "mmol/L",
    "reference_range": "3.5 – 5.1",
    "flag": "L",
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

## `07_digital_ar_en` (synthetic, native_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 6/6 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/07_digital_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-07-30",
  "labs": [
   {
    "test_name_raw": "الكوليسترول الكلي",
    "value_raw": "١٨٨",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ٢٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الكوليسترول الضار",
    "value_raw": "82",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< ١٣٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HDL Cholesterol",
    "value_raw": "35",
    "unit_raw": "mg/dL",
    "ref_range_raw": "> 40",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Triglycerides",
    "value_raw": "٢٣٤",
    "unit_raw": "mg/dL",
    "ref_range_raw": "< 150",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "سكر الدم الصائم",
    "value_raw": "٧٤",
    "unit_raw": "mg/dL",
    "ref_range_raw": "70-100",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "HbA1c",
    "value_raw": "4.4",
    "unit_raw": "%",
    "ref_range_raw": "٤٫٠-٥٫٦",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "07_digital_ar_en",
  "document_id": "07_digital_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-07-30",
  "report_date_original": "٣٠/٠٧/٢٠٢٦",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "reversed_arabic_words"
   }
  ],
  "labs": [
   {
    "test_name": "الكوليسترول الكلي",
    "value": "١٨٨",
    "unit": "mg/dL",
    "reference_range": "< ٢٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الكوليسترول الضار",
    "value": "82",
    "unit": "mg/dL",
    "reference_range": "< ١٣٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HDL Cholesterol",
    "value": "35",
    "unit": "mg/dL",
    "reference_range": "> 40",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Triglycerides",
    "value": "٢٣٤",
    "unit": "mg/dL",
    "reference_range": "< 150",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "سكر الدم الصائم",
    "value": "٧٤",
    "unit": "mg/dL",
    "reference_range": "70-100",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "HbA1c",
    "value": "4.4",
    "unit": "%",
    "reference_range": "٤٫٠-٥٫٦",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "text_layer_garbled_fallback_to_vision"
  ],
  "warnings": []
 }
}
```

</details>

## `19_photo_ar_en` (synthetic, photo, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 3/3 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/19_photo_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-10-26",
  "labs": [
   {
    "test_name_raw": "TSH",
    "value_raw": "2.87",
    "unit_raw": "µIU/mL",
    "ref_range_raw": "0.40 – 4.00",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Free T4",
    "value_raw": "١٫٤٦",
    "unit_raw": "ng/dL",
    "ref_range_raw": "0.80 – 1.80",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "ثلاثي يود الثيرونين الحر",
    "value_raw": "3.4",
    "unit_raw": "pg/mL",
    "ref_range_raw": "2.3 – 4.2",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "19_photo_ar_en",
  "document_id": "19_photo_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-10-26",
  "report_date_original": "26/10/2026",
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
    "test_name": "TSH",
    "value": "2.87",
    "unit": "µIU/mL",
    "reference_range": "0.40 – 4.00",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Free T4",
    "value": "١٫٤٦",
    "unit": "ng/dL",
    "reference_range": "0.80 – 1.80",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "ثلاثي يود الثيرونين الحر",
    "value": "3.4",
    "unit": "pg/mL",
    "reference_range": "2.3 – 4.2",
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

## `14_scanned_ar_en` (synthetic, scanned_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 5/5 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/14_scanned_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": "2026-09-27",
  "labs": [
   {
    "test_name_raw": "ALT (SGPT)",
    "value_raw": "46",
    "unit_raw": "U/L",
    "ref_range_raw": "٧ - ٥٦",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "AST (SGOT)",
    "value_raw": "30",
    "unit_raw": "U/L",
    "ref_range_raw": "١٠ - ٤٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Alkaline Phosphatase",
    "value_raw": "87",
    "unit_raw": "U/L",
    "ref_range_raw": "44 - 147",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "البيليروبين الكلي",
    "value_raw": "1.7",
    "unit_raw": "mg/dL",
    "ref_range_raw": "0.1 - 1.2",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Albumin",
    "value_raw": "4.0",
    "unit_raw": "g/dL",
    "ref_range_raw": "٣٫٥ - ٥٫٠",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "14_scanned_ar_en",
  "document_id": "14_scanned_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": "2026-09-27",
  "report_date_original": "٢٧/٠٩/٢٠٢٦",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "no_text_layer"
   }
  ],
  "labs": [
   {
    "test_name": "ALT (SGPT)",
    "value": "46",
    "unit": "U/L",
    "reference_range": "٧ - ٥٦",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "AST (SGOT)",
    "value": "30",
    "unit": "U/L",
    "reference_range": "١٠ - ٤٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Alkaline Phosphatase",
    "value": "87",
    "unit": "U/L",
    "reference_range": "44 - 147",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "البيليروبين الكلي",
    "value": "1.7",
    "unit": "mg/dL",
    "reference_range": "0.1 - 1.2",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Albumin",
    "value": "4.0",
    "unit": "g/dL",
    "reference_range": "٣٫٥ - ٥٫٠",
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

## `06_digital_ar_en` (synthetic, native_pdf, mixed)

silent error: **False** · wrong/invented values: 0 · labs matched 11/11 (+0 extra) · meds matched 0/0 · needs_review: True · error: None

Thumbnail: `data/runs/ingestion/20261203-171337-mock-truth-v1.1/thumbs/06_digital_ar_en.png`

<details><summary>expected vs actual JSON</summary>

```json
{
 "expected": {
  "document_type": "laboratory_report",
  "report_date": null,
  "labs": [
   {
    "test_name_raw": "كريات الدم البيضاء",
    "value_raw": "٩٫٢",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "٤٫٠ - ١١٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RBC",
    "value_raw": "6.06",
    "unit_raw": "x10⁶/µL",
    "ref_range_raw": "4.50 - 5.90",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "Hemoglobin",
    "value_raw": "١٥٫٢",
    "unit_raw": "g/dL",
    "ref_range_raw": "١٣٫٠ - ١٧٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "الهيماتوكريت",
    "value_raw": "٤٩٫١",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 52.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "متوسط حجم الكرية",
    "value_raw": "٨٧٫٧",
    "unit_raw": "fL",
    "ref_range_raw": "٨٠٫٠ - ١٠٠٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCH",
    "value_raw": "32.1",
    "unit_raw": "pg",
    "ref_range_raw": "27.0 - 33.0",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "MCHC",
    "value_raw": "33.7",
    "unit_raw": "g/dL",
    "ref_range_raw": "٣٢٫٠ - ٣٦٫٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "RDW-CV",
    "value_raw": "15.8",
    "unit_raw": "%",
    "ref_range_raw": "11.5 - 14.5",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "Platelet Count",
    "value_raw": "٢١٠",
    "unit_raw": "x10³/µL",
    "ref_range_raw": "١٥٠ - ٤٠٠",
    "flag_printed": null,
    "page": 1
   },
   {
    "test_name_raw": "Neutrophils %",
    "value_raw": "82.1",
    "unit_raw": "%",
    "ref_range_raw": "40.0 - 75.0",
    "flag_printed": "H",
    "page": 1
   },
   {
    "test_name_raw": "Lymphocytes %",
    "value_raw": "٢٨٫٠",
    "unit_raw": "%",
    "ref_range_raw": "٢٠٫٠ - ٤٥٫٠",
    "flag_printed": null,
    "page": 1
   }
  ],
  "medications": [],
  "expected": null
 },
 "actual": {
  "status": "success",
  "request_id": "06_digital_ar_en",
  "document_id": "06_digital_ar_en",
  "extraction_method": "vision_llm",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": null,
  "report_date": null,
  "report_date_original": "٠٦/٠٣/٢٠٢٦",
  "pages_processed": 1,
  "routes": [
   {
    "page": 1,
    "branch": "vision",
    "reason": "reversed_arabic_words"
   }
  ],
  "labs": [
   {
    "test_name": "كريات الدم البيضاء",
    "value": "٩٫٢",
    "unit": "x10³/µL",
    "reference_range": "٤٫٠ - ١١٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RBC",
    "value": "6.06",
    "unit": "x10⁶/µL",
    "reference_range": "4.50 - 5.90",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "Hemoglobin",
    "value": "١٥٫٢",
    "unit": "g/dL",
    "reference_range": "١٣٫٠ - ١٧٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "الهيماتوكريت",
    "value": "٤٩٫١",
    "unit": "%",
    "reference_range": "40.0 - 52.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "متوسط حجم الكرية",
    "value": "٨٧٫٧",
    "unit": "fL",
    "reference_range": "٨٠٫٠ - ١٠٠٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCH",
    "value": "32.1",
    "unit": "pg",
    "reference_range": "27.0 - 33.0",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "MCHC",
    "value": "33.7",
    "unit": "g/dL",
    "reference_range": "٣٢٫٠ - ٣٦٫٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "RDW-CV",
    "value": "15.8",
    "unit": "%",
    "reference_range": "11.5 - 14.5",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "Platelet Count",
    "value": "٢١٠",
    "unit": "x10³/µL",
    "reference_range": "١٥٠ - ٤٠٠",
    "flag": null,
    "page": 1
   },
   {
    "test_name": "Neutrophils %",
    "value": "82.1",
    "unit": "%",
    "reference_range": "40.0 - 75.0",
    "flag": "H",
    "page": 1
   },
   {
    "test_name": "Lymphocytes %",
    "value": "٢٨٫٠",
    "unit": "%",
    "reference_range": "٢٠٫٠ - ٤٥٫٠",
    "flag": null,
    "page": 1
   }
  ],
  "medications": [],
  "needs_review": true,
  "review_reasons": [
   "mock_provider",
   "text_layer_garbled_fallback_to_vision"
  ],
  "warnings": [
   "report_date_ambiguous_day_month"
  ]
 }
}
```

</details>

