# Labeling your own consented documents

This folder is **git-ignored**, apart from this file and `truth.example.json`. Documents here are never
committed or logged. They are never sent to any provider unless you set
`MEDREC_ALLOW_PRIVATE_TO_PROVIDERS=1` in `.env`.

Only add documents that are **consented and de-identified**. Remove names, national IDs, MRNs, phone
numbers and addresses before adding a document.

## Steps

1. Copy the file here, e.g. `data/private/p001.pdf` (PDF, JPG or PNG).
2. Copy `truth.example.json` to `p001.truth.json` (same stem as the document).
3. Fill in one entry in `results` for **every lab value printed in the document**:
   - `test_name_raw`, `value_raw`, `unit_raw`, `ref_range_raw`, `flag_printed`: type them **exactly as
     printed**. Keep Arabic as Arabic, Arabic-Indic digits as they are (`١٣٫٥`), and `<0.5` as `<0.5`.
   - `test_name_canonical`: a key from `config/tests_catalog.yaml`, or `null` if the test is not in it.
   - `value_numeric`: the number in ASCII (`13.5`). For `<0.5`, write `0.5` and set `value_qualifier` to `"<"`.
   - `ref_low` / `ref_high`: numbers, or `null` for one-sided ranges (`< 200` → low `null`, high `200`).
   - `flag_computed`: `low`, `normal`, `high` or `unknown`, worked out from the printed range: `a - b`
     includes both ends; `< b` and `> a` exclude them.
   - `page`: 1-based page number. Leave `bbox` as `null` unless you want to draw boxes.
4. Fill in the dates as printed (`report_date_raw`) and as ISO (`report_date`), plus `doc_type`
   (`digital_en`, `digital_ar_en`, `scanned`, `photo`, `multipage` or `text_heavy`) and `page_count`.
5. Run the evaluation on private documents only:
   `uv run python -m medrec.cli run --docs "data/private/*" ...`
   (this refuses to call any provider unless the flag above is set).
