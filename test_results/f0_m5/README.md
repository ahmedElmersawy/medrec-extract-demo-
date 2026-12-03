# F0_M5 results

Dataset seed: `42` · generator v1.0 · regenerate with `uv run python -m tools.capture_results --milestone f0_m5`

**Tests:** `============================= 367 passed in 3.53s ==============================` (full log: [pytest.txt](pytest.txt))

| File | What it shows |
|---|---|
| `contact_sheet_3_per_dataset.jpg` | 3 random documents from each dataset that may be committed (part-1 synthetic, Feature 0 synthetic, ClinOCR-Bench MIT). Real or eval-only sets get local-only sheets in `data/external/_contact_sheets/` (D52). |
| `contact_sheet_f0_types_formats.jpg` | One Feature 0 synthetic document per doc_type × source_format. |
| `dataset_coverage.md` | Counts per dataset/split/label status and the coverage matrix (thin cells flagged). |
| `patient_data_check.md` | Local-OCR patient-identifier counts (no text kept). |
| `labeling_queue.md` | The seeded 40-report egypt_labs labelling queue (stubs: todo). |
| `text_layer_external.csv` | Per-page text-layer verdicts for external + part-1 synthetic PDFs. |
