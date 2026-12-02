# Feature 0, Milestone 1: review and plan

Date: 2026-12-02. No code changes in this milestone. Decisions are recorded as D32 to D55 in [`DECISIONS.md`](../DECISIONS.md).

## 1. Inputs

| Input | Where it came from | Status |
|---|---|---|
| Feature 0 spec | `~/Downloads/Feature_0_Document_Ingestion_and_JSON_Extraction.docx` → `docs/feature0_spec.docx` | Copied. Downloads also held `…_Spec-.docx`, an older "Feature **1** … v3" spec. That one converts units (mmol/L → mg/dL), returns per-item `confidence` and claims HIPAA compliance, so it is **not** used (D32). |
| Data-gap pack | `~/Downloads/feature0_data_gap_pack.zip` (nested under `feature0/`) | Copied **unchanged** to `reports/`, `data/external/`, `scripts/datasets/` and `README_FEATURE0_DATA.md`. The fixes below land in M5 as reviewable diffs. |
| `dataset_gap_search.md` in Downloads | Byte-identical to the copy in the zip | — |

## 2. What Feature 0 reuses from part 1

| Part-1 piece | Used for |
|---|---|
| `medrec/parsing.py`: `normalize_digits`, `parse_value`, `parse_ref_range`, `parse_date` | Service: report-date ISO decision (D41) and review triggers (D49). Scorer: value, range and date comparison. |
| `medrec/catalog.py`: `normalize_name`, `normalize_unit`, `Catalog.canonical_for` | Scorer only: matches predicted test names to truth (EN + AR synonyms). The service does **not** canonicalise names; it returns them as printed. |
| `medrec/schema.py` truth format (`*.truth.json`) | The target format for every dataset converter. It gains a `status` field (`todo`/`draft`/`verified`) and `medications[]` (D46). |
| `dataset/` generator (Chromium → PDF, `degrade.scan/photo`, fonts, reproducibility) | Extended for prescriptions, sick-leave forms, vaccination records, radiology and discharge reports, `.docx`, mixed PDFs and broken layers (M5). |
| `config/prices.yaml` + cost-from-usage logic | `--dry-run` estimate and measured cost per page. |
| `config/routing.yaml` classifier thresholds | Shared text-layer check (D44): one implementation, used by both the router and `check_text_layer.py`. |
| `medrec/storage.py` cache, `tools/capture_results.py` | Eval harness only (the cache stays off in the service; D37). M5 and M6 visuals go to `test_results/f0_m*/`. |

**Missing from part 1:** part 1 stopped after its milestone 2, so the **scorer and eval harness do not exist yet** (they were part-1 M3). Feature 0 M6 builds them as `medrec/eval/` so that part-1 A1–A4 can use the same code later (D33).

## 3. Conflicts found and how I resolve them

| # | Conflict | Resolution |
|---|---|---|
| C1 | `make eval-ingestion --dry-run` / `--yes`: `--dry-run` is **make's own flag** (`-n`), so make would only *print* the command. `--yes` makes make exit with "unrecognized option". | Use `make eval-ingestion DRY_RUN=1` / `YES=1`, or `ARGS="--dry-run --datasets synthetic"`. The underlying `uv run python -m medrec.eval.ingestion --dry-run` works as written (D34). |
| C2 | `make` itself does not run on this Mac (no Xcode Command Line Tools; part-1 D20). A system dialog asking to install them may have just appeared, triggered by a `python3` call during this review. | Accept that dialog or run `xcode-select --install`. Until then, every target has a documented `uv run …` equivalent. |
| C3 | Part-1 rule 7 (page + bbox for every value) vs. a flat public JSON with `page` only. | The internal result keeps `page` and an optional `source_ref`. The public JSON exposes only `page`. No bbox is requested from the service models, which keeps output tokens down. |
| C4 | Part 1 computes normal/abnormal flags in code. Feature 0 forbids any normal/abnormal output. | The service copies the **printed** flag only. `compute_flag` stays in the scorer, where it is used only to score truth. |
| C5 | Part-1 storage keeps originals on disk with SHA-256. Feature 0 requires zero disk retention. | The service never imports `medrec.storage`. A test asserts that no files are written during a request (D37). |
| C6 | The spec renders pages at 300 DPI, but the vision model downscales large images anyway. | Render at 300 DPI (the spec), then cap the long edge at `MAX_IMAGE_EDGE` (D40). Pixels the model never sees cost latency and memory but no tokens. |
| C7 | Correction 6 (ISO date only when unambiguous) vs. part-1 `parse_date`, which assumes day-first and converts Hijri. | The service reuses `parse_date` but sets `report_date = null` when the parse applied `dmy_assumed_ambiguous` or any Hijri rule. `DATE_DAY_FIRST=false` is the default (D41). |
| C8 | "`LLM_PROVIDER=mock` used automatically when no key" vs. fail-closed (rule 5): mock data returned as `success` could reach the backend. | Mock fallback is allowed, but every mock response has `needs_review: true`, `review_reasons: ["mock_provider"]` and a warning. `/health` reports the provider (D38). |
| C9 | Private-data flag: part 1 uses `MEDREC_ALLOW_PRIVATE_TO_PROVIDERS`, Feature 0 uses `ALLOW_PRIVATE_DATA`. | `ALLOW_PRIVATE_DATA` becomes the single name and the old name is still accepted. `data/private/README.md` + `truth_template.json` are added; the part-1 `LABELING.md` is kept and linked (D48). |
| C10 | **Chromium-made Arabic PDFs (our synthetic set) keep Arabic *words* in logical order but Arabic-Indic *digit runs* reversed.** Measured on docs 06–09: 0 reversed common words (1 false hit in doc 09), but `١٥٫٢` extracts as `٢٫٥١`. The pack's word-based `reversed_hint` passes these pages as clean. The text branch would then return wrong values that look valid: silent errors. | The text-layer check also flags **Arabic-Indic digits in the text layer** and routes the page to vision with reason `arabic_indic_digits_in_text_layer`. A reversed decimal cannot be told apart from a real one, so this fails closed (D45). Part-1 D26 is corrected. |
| C11 | The pack's `make_labeling_queue.py` writes truth stubs to `data/truth/egypt_labs/`, which was **not git-ignored**. Stubs filled from real reports would hold real patient values. | `data/truth/` is now git-ignored. Stubs move to `data/external/egypt_labs/truth/` (D47). |
| C12 | The pack's `to_heic.py` example writes HEICs made from **real** Egypt reports into `data/synthetic/heic`. | Derived files stay with their source: `data/external/<id>/derived/heic/`. They inherit its licence, patient-data status and **split**, so there is no dev/holdout leakage (D50). |
| C13 | The 80/20 split is per document, but HEIC copies and the ClinOCR template triplets (docx / native PDF / scan) are the same content in several files. | Split by a `group_id` (source document), not by file (D50). |
| C14 | `instructor` is suggested, but part 1 uses native structured outputs. | Native structured outputs on both SDKs (Anthropic `output_config.format` json_schema; OpenAI `response_format`), plus Pydantic validation and **one** retry, which raises a review trigger. This means one fewer dependency (D42). |
| C15 | The spec's request body has `callback_url` (in the old v3 spec only) and arbitrary metadata. | MVP: synchronous only. `callback_url` is rejected with a 422 if it is set, so it is never silently ignored. `document_id`, `source_name`, `recorded_at` and similar fields are echoed back (D43). |
| C16 | Docker / docker-compose cannot be verified here (**Docker is not installed**). | M2 verifies uvicorn + `/docs` locally and writes the Dockerfile and compose file. `docker compose up` gets verified once Docker Desktop is installed (§5). |

## 4. Review of the pack scripts

None of these has been run yet. All fixes are applied in M5, each with a test.

### `fetch_external.py`
| Severity | Issue | Fix |
|---|---|---|
| bug | `r.read()` loads the whole file into memory, with no size cap. | Stream in 1 MiB chunks with `MAX_DOWNLOAD_MB`. Write to `*.part`, then rename. |
| bug | An interrupted download leaves a partial file that is then treated as "done" forever (`if dest.exists()`). | Write to `.part` and rename only after the SHA-256 is computed. On a re-run, compare against the manifest hash. |
| bug | `--only x` **overwrites** `manifest_external.csv`, losing every other dataset's rows. | Merge by `(id, path)`. |
| bug | A missing `huggingface_hub` calls `sys.exit`, which kills the whole run, contradicting "skip and continue". | Report as `[skip]` and continue. |
| spec | `[your email]` placeholder in the User-Agent. | `DATA_CONTACT_EMAIL` from `.env`. If unset, a generic UA without an email (no personal details sent by default). |
| spec | Writes to `data/external/<id>/`. | `data/external/<id>/raw/`. |
| spec | Core datasets are missing. | Add `egypt_labs` (Mendeley "download all" zip), `arabic_rx` (Kaggle, **pinned version**, skipped without `~/.kaggle/kaggle.json`), `clinocr` (HF, skipped if gated without `HF_TOKEN`) and `clinocr_templates` (GitHub `templates/`). Extras only with `--datasets +extras`. |
| minor | No HTTPS-only check, and redirects are followed to any host. | HTTPS only; log the final host. |

### `check_text_layer.py`
| Severity | Issue | Fix |
|---|---|---|
| bug | Requires `pdftotext` (poppler), which is **not installed** here and is not a Python dependency. It also uses a different extractor from the router, so the two could disagree on "broken" (the prompt requires that they agree). | Move the logic to `medrec/textlayer.py` and run it on **PyMuPDF per-page** text. The router and the script both call it. |
| bug | Whole-document verdict only. | Per-page verdict (the router routes per page). Document summary = worst page. |
| bug | `reversed_hint` fires on tiny counts (1 reversed word out of 1 = 1.0); doc 09 already has 1 reversed hit. | Require at least 5 common-word hits before the ratio counts. |
| gap | No `(cid:NN)` check, no U+FFFD / mojibake check (`Ø§Ù„`), no "valid letters + digits" ratio (correction 3), no Arabic-Indic digit check (C10). | Add all four. Each one sets a named reason for the route trace. |
| minor | `arabic_ratio` counts Arabic digits and punctuation over *letters*, so it can exceed 1. `﻿` (BOM) counts as a presentation form. | Count letters only; drop U+FEFF. |

### `to_heic.py`
| Severity | Issue | Fix |
|---|---|---|
| check | The orientation table (6 → pixels rotated 90° CCW, 8 → 270°) matches `ImageOps.exif_transpose`. But the claim that pillow-heif writes an **`irot` box** from the EXIF tag is unverified, and pillow-heif's reader may apply `irot` *and* leave EXIF 274 set, which is the double-rotation bug this set is meant to catch. | M3 test: write o1/o3/o6/o8, decode through our `image_prep`, and assert the page is upright (compare with the source). Also inspect the file for `irot`. |
| bug | No guard for `--src` containing HEIC (re-encoding HEIC → HEIC) or tiny images. | Skip existing HEICs; record skipped files. |
| spec | Default `--dst data/synthetic/heic` mixes real-derived and synthetic files. | See C12. |

### `inspect_truth.py`
| Severity | Issue | Fix |
|---|---|---|
| gap | Does not read `.parquet` (HF `clinocr` and `misraj` use parquet). | Add parquet via `pyarrow` (schema only). |
| privacy | The `medications[].name` hint `"name"` also matches `patient_name`, so patient columns would be mislabelled as drug names. | Separate `PHI-like` column report (`patient`, `name`, `mrn`, `id`, `phone`, `national`). **Column names only, never cell values.** |
| minor | The read-only xlsx workbook is never closed; a README `.md` file is listed as annotation. | Close it; skip README/LICENSE. |

### `make_labeling_queue.py`
| Severity | Issue | Fix |
|---|---|---|
| bug | Strata are matched on the **absolute** path, so a keyword anywhere in the repo path decides the stratum. `"pdf"` is checked before `"scan"` and matches the `.pdf` *extension*, so every scanned PDF lands in `pdf_to_image`. | Match only on the path relative to `--src`, without the extension. Order: mobile → scanner → pdf-to-image. Set the real keywords once the data is downloaded. |
| bug | `id = p.stem` collides across lab folders (e.g. `1.jpg` in each), so stubs silently overwrite each other. | `id` = slug of the relative path (+ short hash). |
| bug | A multi-image report (one image per page) gets split into separate "reports". | Group pages into documents by folder or name pattern once the layout is known. |
| privacy | Stubs go to `data/truth/`, which was not ignored. | C11. |
| format | Stub fields (`tests[]`) differ from the part-1 truth format (`results[]`). | Use the part-1 truth format + `status`. |
| minor | `unknown` files are only counted. | Log each `unknown` path to `reports/labeling_queue_unknown.txt` (paths only). |

### Other pack files
- `LICENCES.md`: kept as the source of truth. M5 updates the rows for `arabic_rx` and `clinocr` with the exact wording and link once the live pages and repo `LICENSE` are read.
- `manifest_additions.csv`: its `doc_type` and `format` values are free text. The converter maps them to the manifest enums.
- `data_request_emails.md`: untouched. **No email will be sent.**
- `README_FEATURE0_DATA.md`: paths updated to `data/external/<id>/raw/` in M5.

### Patient-data check: who looks at the images
`egypt_labs` and `arabic_rx` may show real names, IDs or phone numbers. If I (Claude Code) opened those images to count them, the images would be sent to Anthropic, which is a provider. So the check runs **locally**: OCR on this machine plus pattern rules, counts only. I also write a local contact sheet that you confirm by eye. I never view it (D54).

## 5. Environment on this machine

| Need | Status | Effect |
|---|---|---|
| Python 3.12 + uv | ✅ | — |
| `make` | ❌ (needs Xcode CLT) | `uv run` equivalents until `xcode-select --install` is run. |
| Docker | ❌ not installed | `docker compose up` is unverified until Docker Desktop is installed. |
| LibreOffice | ❌ | ClinOCR `.docx` → native PDF: fall back to Microsoft Word (installed) via `docx2pdf`, or skip with a message (D51). |
| poppler `pdftotext` | ❌ | Not needed after the PyMuPDF rewrite. |
| Kaggle `~/.kaggle/kaggle.json` | ❌ | `arabic_rx` is skipped (not failed) until it is added. |
| `HF_TOKEN` | ❌ | Fine for public HF datasets; gated ones are skipped. |
| `ANTHROPIC_API_KEY` / `.env` | ❌ (expected) | Mock provider + `--dry-run` only, as requested. |
| Network | Mendeley, HF, GitHub, Crelio, KSU and MOH-SA reachable. kaggle.com and moh.gov.bh root URLs return 404 (direct file URLs are tested in M5). | — |

## 6. Plan

| M | Deliverable | Verified by (no keys) |
|---|---|---|
| 2 | `services/ingestion/`: config, security, schemas, mapper, filetype + limits, mock provider, `/health`, Dockerfile, compose file, pinned `requirements.txt` (exported from `uv.lock`) | pytest; `uvicorn` + `/docs` loads; snapshot test of the public JSON |
| 3 | `docx_reader`, `pdf_reader` + shared `medrec/textlayer.py`, `image_prep` (EXIF + HEIC, `irot` once), per-page `router_engine` + trace | Fixture PDFs: native EN, native AR, reversed AR, presentation-form AR, `(cid:)`, Arabic-Indic digits, no text, mixed; HEIC o1/o3/o6/o8 round trip |
| 4 | Anthropic + OpenAI adapters (not called in tests), batching (4 pages/call) + merge, review triggers, both endpoints, SSRF-safe fetch, error shape + codes | `respx` SSRF suite; identical JSON from both endpoints; one test per review trigger; temp-dir watcher for zero retention |
| 5 | Fixed pack scripts, `make datasets`, text-layer report, `inspect_truth` field map, labelling queue (stubs), synthetic generator extension (~130 docs + 40 HEIC), `data/manifest.csv` with grouped 80/20 split, patient-data check (counts only), coverage matrix | Counts, matrix, contact sheets in `test_results/f0_m5/`, licence ASK list, failed downloads with reasons |
| 6 | `medrec/eval/` scorer + `eval-ingestion` (`--datasets`, `--limit-per-dataset`, `--split`, `--dry-run`, `--yes`); prices re-checked | Mock run end to end (mock answers from truth → scorer ≈100 % sanity check); dry-run routes + cost estimate. **Stops here for keys.** |
| 7–8 | Real runs, failures report, README with real numbers | After keys + your clearance |

**Model note (you should know this before M4):** Sonnet 5.5 and Opus 5.5 requests will send Anthropic's server-side fallback option (`fallbacks: "default"`, beta `server-side-fallback-2026-07-01`). If the primary model is overloaded, the API may answer with its designated fallback model. Every page trace records the model that actually answered, and cost is computed for that model. Set `LLM_SERVER_FALLBACKS=false` to turn this off (D53).

**Budget sanity check (refined in M6):** the default real run is about 250 documents / about 400 pages, excluding `egypt_labs` and `arabic_rx` until you clear them. Vision pages dominate at roughly $0.02–0.04 per page on Sonnet 5.5 (raw_text on, adaptive thinking). That puts the estimate inside the $10–20 target, with the exact figure in the M6 dry run.
