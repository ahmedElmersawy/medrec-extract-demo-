# AI Document Ingestion Microservice (Feature 0, MVP v1.1)

> Demo service. Synthetic and test data only; not for clinical use. This project makes **no HIPAA or PDPL
> compliance claim**.

A FastAPI service that takes one medical document (native PDF, scanned PDF, phone photo, HEIC, WEBP, TIFF or Word
`.docx`; Arabic, English or both; lab report or prescription) and returns a **flat, minimal JSON**. It **extracts
only**: no diagnosis, no normal/abnormal judgement, no summaries, no unit or Hijri conversion. Values come back
exactly as printed (`"<0.5"`, `"١٣٫٥"`), and a printed H/L/* flag is copied as printed.

## Run it

**Locally** (Python 3.11 or 3.12, [uv](https://docs.astral.sh/uv/)):

```bash
uv sync --extra service
cp services/ingestion/.env.example services/ingestion/.env     # set INTERNAL_API_KEY (and ANTHROPIC_API_KEY)
cd services/ingestion && uv run uvicorn app.main:app --reload  # or: make service
# Swagger UI: http://localhost:8000/docs  (use "Authorize" with your INTERNAL_API_KEY)
```

**Docker** (the build context is the repo root, because the service imports the shared `medrec` package):

```bash
cd services/ingestion && cp .env.example .env && docker compose up --build    # or: make service-docker
```

The container runs as a non-root user with a read-only filesystem, a 64 MB in-memory `/tmp`, `cap_drop: ALL`
and `no-new-privileges`. *`docker compose up` has not been run yet: Docker is not installed on the build
machine.*

**With no keys at all**, the service starts with the **mock provider** and logs a warning. Every mock response
has `needs_review: true` and `review_reasons: ["mock_provider"]`, so fixture data can never pass as an
extraction. Without `INTERNAL_API_KEY`, every `/api/v1/ai/*` call returns 401.

## Endpoints

Both endpoints run the same pipeline and return the same JSON for the same file.

```bash
# 1. Upload (local testing / Swagger)
curl -s http://localhost:8000/api/v1/ai/ingest-upload \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" \
  -F "file=@lab_report.pdf" -F "document_id=doc_10293" -F "include_raw_text=false"

# 2. Backend integration: a pre-signed https URL on an allowed host
curl -s http://localhost:8000/api/v1/ai/ingest-document \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" -H "Content-Type: application/json" \
  -d '{"file_url": "https://my-bucket.s3.amazonaws.com/u1/lab.pdf?X-Amz-Signature=...", "document_id": "doc_10293"}'

curl -s http://localhost:8000/health
```

`/ingest-document` is synchronous. `callback_url` is not supported in v1 and gets a 422 if set. `mime_type` is
informational only: the type always comes from the file's bytes.

### Response (MVP v1.1)

```json
{
  "status": "success", "request_id": "uuid", "document_id": "doc_10293",
  "extraction_method": "mixed",
  "document_type": "laboratory_report",
  "language": "mixed",
  "organization": "مختبر النخيل / Nakheel Lab",
  "report_date": null,
  "report_date_original": "١٥/٠٩/١٤٤٧هـ",
  "pages_processed": 3,
  "routes": [{"page": 1, "branch": "pdf_text", "reason": "text_layer_ok"},
             {"page": 2, "branch": "vision", "reason": "reversed_word_order"},
             {"page": 3, "branch": "skipped", "reason": "blank_page"}],
  "raw_text": "…",
  "labs": [{"test_name": "Hemoglobin A1c", "value": "7.2", "unit": "%", "reference_range": "4.0 - 5.6",
            "flag": "H", "page": 1}],
  "medications": [{"name": "Doxovent", "dosage": "200 mg", "route": "oral", "frequency": "1+0+1",
                   "duration": "continue", "instructions": null, "page": 1}],
  "needs_review": true, "review_reasons": ["text_layer_garbled_fallback_to_vision"],
  "warnings": ["report_date_hijri_not_converted"]
}
```

- `report_date` is ISO **only** for a Gregorian, unambiguous date (year-first, a day above 12, or a month
  name). Hijri dates and `04/03/2026`-style dates give `null`, with the original kept. Set `DATE_DAY_FIRST=true`
  to read ambiguous dates day-first.
- `extraction_method`: `docx_text_llm` · `pdf_text_llm` · `vision_llm` · `mixed` (blank pages don't count).
- `document_type`: `laboratory_report` · `prescription` · `radiology_report` · `discharge_summary` · `other`.
- The output shape lives only in `app/schemas.py` plus `app/mapper.py`. A snapshot test makes any change visible.

### Errors

Every error has the same shape: `{"status": "error", "error_code", "message", "request_id"}`. Messages never
contain document text or the URL.

| HTTP | error_code |
|---|---|
| 400 | `empty_file`, `url_not_allowed`, `invalid_request` |
| 401 | `unauthorized` |
| 413 | `file_too_large`, `too_many_pages`, `image_too_large` |
| 415 | `unsupported_file_type`, `legacy_doc_unsupported` (`.doc`) |
| 422 | `encrypted_document`, `corrupt_file`, `empty_document` (all pages blank), `callback_not_supported`, `validation_error` |
| 500 | `internal_error` |
| 502 | `provider_error` (including a model refusal or output invalid twice), `fetch_failed` |
| 504 | `provider_timeout`, `fetch_timeout` |

## How a document is processed

1. **Type check** from magic bytes, then limits (20 MB, 30 pages, 80 MP). The file stays in memory.
   Starlette's spill-to-disk is disabled and the request body is capped, and a test checks that nothing
   touches disk.
2. **Routing per page:**
   - DOCX: paragraphs, tables (merged and nested), text boxes, headers and footers, in reading order.
   - PDF pages use the **Arabic-aware text-layer check** (`medrec/textlayer.py`, shared with the dataset
     scripts). A page takes the cheap text branch only if its text layer can be trusted. Reversed, fragmented,
     presentation-form, word-order-reversed or ligature-broken Arabic, `(cid:)` codes, mojibake, Arabic-Indic
     digits, and OCR layers on scans all go to **vision**.
   - Blank pages are skipped.
   - Images are oriented from EXIF; HEIC `irot` is applied exactly once.
3. **Extraction:** `claude-haiku-5-5` for text pages, `claude-sonnet-5-5` for images, in batches of 4 pages run
   in parallel. Native structured outputs, validated with Pydantic and retried once. Server-side fallbacks are
   on for Sonnet/Opus 5.5, and the model that actually answered is recorded.
4. **Review triggers** (in code, never decided by the model):
   - a garbled text layer that fell back to vision;
   - a lab value without a name, or a name without a value;
   - the same test with conflicting values;
   - a medication without a dosage or frequency;
   - handwriting;
   - a retried model output;
   - `document_type: other`;
   - no items on a lab report or prescription;
   - a DOCX with unread pictures;
   - the mock provider.

## Configuration (`.env`, environment only)

| Variable | Default | Notes |
|---|---|---|
| `INTERNAL_API_KEY` | — | required for `/api/v1/ai/*` (constant-time compare) |
| `LLM_PROVIDER` | `anthropic` | `anthropic` · `openai` · `mock`; no key → `mock` + warning |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` | — | |
| `TEXT_MODEL` / `VISION_MODEL` | `claude-haiku-5-5` / `claude-sonnet-5-5` | required for `openai` |
| `TEXT_EFFORT` / `VISION_EFFORT` | `low` / `medium` | thinking depth |
| `LLM_SERVER_FALLBACKS` | `true` | Sonnet/Opus 5.5 server-side fallback |
| `LLM_TIMEOUT_SECONDS` / `LLM_MAX_RETRIES` | `60` / `3` | SDK backoff on 429/5xx |
| `VISION_BATCH_PAGES` / `LLM_CONCURRENCY` | `4` / `4` | |
| `INCLUDE_RAW_TEXT` | `true` | vision pages transcribed in the same call |
| `ALLOWED_URL_HOSTS` | `*.amazonaws.com,storage.googleapis.com` | `*.x` = subdomains only |
| `FETCH_TIMEOUT_SECONDS` / `FETCH_MAX_REDIRECTS` | `20` / `3` | same host only |
| `MAX_FILE_MB` / `MAX_PAGES` / `MAX_IMAGE_MEGAPIXELS` | `20` / `30` / `80` | |
| `MAX_IMAGE_EDGE` / `RENDER_DPI` | `1568` / `300` | image cap sent to the model |
| `DATE_DAY_FIRST` | `false` | |
| `CACHE_ENABLED` | `false` | ignored: the service never caches to disk |

## Results

**No real-model results yet.** The evaluation runs on real models only after API keys are added.
What exists now:

- `make eval-ingestion DRY_RUN=1`: the planned routes per page and an **estimate of $6.83** for the default dev
  run (193 documents, 289 pages; held datasets excluded). See `test_results/f0_m6/dry_run.txt`.
- `make eval-ingestion PROVIDER=mock-truth`: a wiring check in which the provider answers from the truth files.
  Every field scores 100 %, which shows that the pipeline and scorer agree. It is **not** a model result.

The real results table (silent-error rate first) will replace this section after the first real run.

## Limitations (honest list)

- **No real Saudi documents yet.** Saudi coverage is synthetic (generator in `dataset/f0/`) until your own
  collection or the data requests arrive.
- **Most Arabic-body and Hijri coverage is synthetic**, built with one font family and a few layouts. Expect
  real documents to score worse than the synthetic set.
- **Small verified samples.** Real field truth: 0 documents so far (CrelioHealth pages 6–8 are `draft`;
  the egypt_labs queue is `todo`). ClinOCR-Bench is verified for raw text only.
- **Licences:** several sources are eval-only (CrelioHealth, MOH and SFDA material) and are never redistributed.
  egypt_labs (CC BY 4.0) and arabic_rx (MIT) are **on patient-data hold** until you clear them.
- **Hijri conversion is deferred.** Hijri report dates return `report_date: null`.
- **Handwriting accuracy is unmeasured on real prescriptions.** The synthetic handwriting is a font, not a hand.
- **Arabic table pages almost always go to vision:** PyMuPDF extracts mixed Arabic and number rows in visual
  order, even from well-formed PDFs. This is safe, but costs more than the text branch.
- **The OpenAI adapter has never run live** (tested against a fake client only).
- **SSRF:** DNS is resolved separately for the check and for the connection (a rebinding window), limited by the
  host allowlist.
- **Docker** is written but not yet run on this machine.
