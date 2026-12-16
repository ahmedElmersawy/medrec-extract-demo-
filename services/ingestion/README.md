# AI Document Ingestion Microservice (Feature 0, MVP v1.1)

> Demo service. Synthetic and test data only; not for clinical use. This project makes **no HIPAA or PDPL
> compliance claim**.

A FastAPI service that takes one medical document (native PDF, scanned PDF, phone photo, HEIC, AVIF, WEBP, TIFF or
Word `.docx`, or several photos/PDFs of one report; Arabic, English or both) and returns a **flat, minimal JSON**. It **extracts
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
and `no-new-privileges`. Give it **≥ 1.5 GB RAM** (each of the 2 workers grows to 600–700 MB under load).
*The image itself has not been built yet (Docker is not installed on the build machine); the same
requirements and start command were run in a clean Python 3.11 environment and load-tested: see
`reports/load_test.md`.*

**With no keys at all**, the service starts with the **mock provider** and logs a warning. Every mock response
has `needs_review: true` and `review_reasons: ["mock_provider"]`, so fixture data can never pass as an
extraction. Without `INTERNAL_API_KEY`, every `/api/v1/ai/*` call returns 401.

## Endpoints

All endpoints run the same pipeline and return the same JSON for the same file.

```bash
# 1. Upload (local testing / Swagger)
curl -s http://localhost:8000/api/v1/ai/ingest-upload \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" \
  -F "file=@lab_report.pdf" -F "document_id=doc_10293" -F "include_raw_text=false"

# 1b. One report sent as several photos or PDFs: repeat `files`, in page order (max 10 files, 30 pages)
curl -s http://localhost:8000/api/v1/ai/ingest-upload \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" \
  -F "files=@page1.jpg" -F "files=@page2.jpg" -F "files=@page3.heic"

# 2. Backend integration: a pre-signed https URL on an allowed host
curl -s http://localhost:8000/api/v1/ai/ingest-document \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" -H "Content-Type: application/json" \
  -d '{"file_url": "https://my-bucket.s3.amazonaws.com/u1/lab.pdf?X-Amz-Signature=...", "document_id": "doc_10293"}'

# 3. FHIR JSON as the request body (a Bundle, one resource, or NDJSON). Also accepted as a `file` upload.
curl -s "http://localhost:8000/api/v1/ai/ingest-fhir?document_id=doc_10293" \
  -H "X-Internal-API-Key: $INTERNAL_API_KEY" -H "Content-Type: application/fhir+json" \
  --data-binary @samples/fhir_lab_and_meds_synthetic.json

curl -s http://localhost:8000/health
```

### FHIR input

FHIR JSON is read by code, without a model: no model cost, no model mistakes, about 1 ms. It works on all three
endpoints (detected from the bytes). `extraction_method` is `fhir_structured` and the one route is
`{"page": 1, "branch": "fhir", "reason": "fhir_json"}`.

| FHIR | Becomes |
|---|---|
| `Observation` (category `laboratory`, or no category), incl. panels (`hasMember`) and `component` | `labs[]`: name = `code.text` (else the coding display), value and unit from `value[x]` with the comparator (`<0.5`), `referenceRange` (text, else `low - high`), `flag` = the source's `interpretation` code |
| `DiagnosticReport` | its `result` Observations first, in order; `report_date` from `effective[x]`/`issued`; `organization` from a `performer` that is an Organization |
| `MedicationRequest` / `MedicationStatement` | `medications[]`: name (concept or referenced/contained `Medication`), dose, route, frequency from `timing`, duration, instructions (`text`, `patientInstruction`, as needed) |
| `AllergyIntolerance` | `allergies[]`: substance (`code`, else the reaction's `substance`), category, criticality, reactions (the manifestations), clinical and verification status (codes), date recorded |
| `Condition` | `conditions[]`: name, category (problem list / encounter diagnosis), clinical and verification status (codes), onset, date recorded |
| `Composition` | only its `date`, as the report date when the file has no lab report or prescription (a patient summary) |
| `Patient`, `Practitioner`, everything else | ignored; people's details are never copied |

Values are copied as written: decimals keep their digits (`13.50` stays `13.50`), nothing is converted. Vital-sign
Observations (blood pressure, heart rate...) go to `vitals[]`; other non-lab Observations (social history, surveys)
are skipped with a warning; `entered-in-error` /
`cancelled` resources are skipped with a warning; `preliminary` results add review reason `fhir_result_not_final`;
value types not read (e.g. `valueSampledData`) add `fhir_value_type_not_read`. FHIR XML gets a 415 (send JSON).
Allergies and conditions whose `verificationStatus` is `entered-in-error` or `refuted` are skipped with a warning;
everything else is kept with its status as written (an inactive or resolved one is still listed). `allergies[]` and
`conditions[]` are in v1.1 only (empty for scans and photos; the v1 contract is unchanged). A file mixing labs,
medications and vitals, or holding allergies or conditions, gets `document_type: "other"` (the JSON has no type for
a mixed record or a patient summary); for data read by code this does not add a review flag (nothing was guessed). Limit: `MAX_FHIR_RESOURCES` (default 10000) -> 413 `too_many_resources`. A made-up example is in
`samples/fhir_lab_and_meds_synthetic.json`.

### Other intake channels

All of them end in the same JSON. Structured data (FHIR, Apple Health, health links) is read by code, never by a
model; each answer says how in `extraction_method`.

| Channel | How | Notes |
|---|---|---|
| Apple Health export | upload `export.zip` (Health app → profile → Export All Health Data) to `/ingest-upload` | `extraction_method: "apple_health_export"`. `vitals[]`: latest `VITALS_PER_TYPE` readings of blood pressure, heart rate, resting heart rate, oxygen saturation (Apple's 0.97 "%" shown as 97), temperature, weight, height, BMI, glucose, breathing rate. Steps, workouts, sleep are not read. `clinical-records/*.json` (FHIR, where the hospital is connected) → labs, medications, allergies and conditions. Own size limit `MAX_HEALTH_EXPORT_MB` (100); read as a stream in memory; XML entities refused; device names (often a person's name) never copied |
| SMART Health Link / Card, QR photo | `POST /api/v1/ai/ingest-health-link`, form fields `link` (`shlink:/…`, a viewer URL with `#shlink:/…`, or `shc:/…`) and `passcode`, or a file `qr_image` | `extraction_method: "health_link"`. Links: the service asks the link's server (any public https host, same SSRF rules as the URL fetch) for the files and decrypts them. Cards: the signature is checked against `<issuer>/.well-known/jwks.json`; a bad signature fails closed (`invalid_signature`); keys that cannot be fetched → review flag `health_card_signature_not_checked`. A good signature proves who signed, not that the signer is trusted (no issuer list yet). The link holds the decryption key: never logged |
| Email forwarding | `POST /api/v1/ai/ingest-email` with the raw email (`Content-Type: message/rfc822`) | Any inbound-email provider that can POST the raw message: Cloudflare Email Workers (`message.raw`), Amazon SES (raw to S3/SNS, then POST), Mailgun (`message-mime`), SendGrid Inbound Parse ("POST the raw, full MIME message"). Every report attachment (also inside a forwarded email) is one document: `{"documents": [{"attachment", "result" or "error", "needs_review"}], "skipped_attachments", "sender_check"}`. Inline pictures under `EMAIL_MIN_INLINE_IMAGE_KB` (logos) are skipped. The email's text, subject and addresses are never read into the output. `sender_check` (spf/dkim/dmarc) comes from the top `Authentication-Results` header: trust it only if our provider adds it. The service never sends email |
| WhatsApp Business bot | `GET`/`POST /webhooks/whatsapp` (Meta Cloud API webhook) | **Off** (`WHATSAPP_ENABLED=false`) and on hold: Meta's policy on health data needs legal sign-off first. When on: checks Meta's signature (`WHATSAPP_APP_SECRET`), answers 200 at once, downloads each document/photo from Meta's hosts only, runs the pipeline, and POSTs `{wa_id, message_id, result or error}` to `WHATSAPP_RESULT_URL` (with the internal key). No health content is sent into WhatsApp; `WHATSAPP_REPLY=true` only sends "Received. Open the app to see it." |
| Camera scan, "Share to app", request letter | the installable test app (see "Team test page") | phone side |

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
  "page_texts": [{"page": 1, "text": "…"}, {"page": 2, "text": "…"}],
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
  to read ambiguous dates day-first (the Gulf), or `DATE_MONTH_FIRST=true` to read them month-first (the US copy:
  `04/03/2026` = 3 April). Never both.
- `extraction_method`: `docx_text_llm` · `pdf_text_llm` · `vision_llm` · `mixed` (blank pages don't count).
- `document_type`: `laboratory_report` · `prescription` · `radiology_report` · `discharge_summary` · `other`.
- `allergies` (v1.1 only): from FHIR / Apple Health / health-link files with every field, or **read by the
  model from the pages** with only `substance`, `reactions` and `page` (status, criticality and dates are never
  filled in). The model lists only what the document says the patient is allergic to or intolerant of: "no known
  allergies", a relative's allergy, a side effect not called an allergy or a question about one give no item. On a
  page with a text layer, an allergy whose name is not written on that page is dropped (warning
  `allergies_dropped`). Every model-read allergy adds review reason **`allergies_read_by_model`**: a person checks
  it before it is relied on.
- `conditions` (v1.1 only): from structured files with every field, or **read by the model from the pages** with
  only `name`, `onset` (as printed, else null) and `page`; status, category and dates are never filled in. The
  model lists only diagnoses and conditions the document says the patient has. A suspected, provisional or "rule
  out" diagnosis, one ruled out, a relative's condition, a symptom on its own, a high test result, a normal finding,
  or a condition guessed from a medicine gives no item. A resolved or past condition is kept with that word in its
  name as printed ("Anaemia - resolved"). The same page-text check applies (warning `conditions_dropped`), and every
  model-read condition adds review reason **`conditions_read_by_model`**.
- The output shape lives only in `app/schemas.py` plus `app/mapper.py`. A snapshot test makes any change visible.

### Errors

Every error has the same shape: `{"status": "error", "error_code", "message", "request_id"}`. Messages never
contain document text or the URL.

| HTTP | error_code |
|---|---|
| 400 | `empty_file`, `url_not_allowed`, `invalid_request` |
| 401 | `unauthorized` |
| 413 | `file_too_large`, `too_many_pages`, `image_too_large`, `too_many_files` (more than `MAX_FILES_PER_REPORT`, or report attachments in one email), `too_many_resources` (FHIR) |
| 415 | `unsupported_file_type`, `legacy_doc_unsupported` (`.doc`), `unsupported_combination` (a Word, FHIR or Apple Health file sent with other files) |
| 422 | `encrypted_document`, `corrupt_file`, `empty_document` (all pages blank, or FHIR / Apple Health / health link with nothing to read), `callback_not_supported`, `validation_error`, `no_attachments` (email), `invalid_health_link`, `invalid_signature`, `health_link_expired`, `passcode_required`, `qr_not_found` |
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
   - Images are oriented from EXIF; HEIC `irot` is applied exactly once. AVIF is read like any photo.
   - Several files of one report: each file gets every check above, then pages are numbered in upload order.
3. **Extraction:** `claude-haiku-5-5` for text pages, `claude-sonnet-5-5` for images, in batches of 4 pages run
   in parallel. Native structured outputs, validated with Pydantic and retried once. Server-side fallbacks are
   on for Sonnet/Opus 5.5, and the model that actually answered is recorded. Optional **backup model on another
   provider** (`FALLBACK_*`): if the main model fails or times out, the same pages go to the backup and the
   response carries the warning `backup_model_used`.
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
| `LLM_PROVIDER` | `anthropic` | `anthropic` · `openai` · `gemini` · `openrouter` · `mock`; no key → `mock` + warning |
| `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GEMINI_API_KEY` / `OPENROUTER_API_KEY` | — | |
| `TEXT_MODEL` / `VISION_MODEL` | `claude-haiku-5-5` / `claude-sonnet-5-5` | required for `openai` and `openrouter` |
| `FALLBACK_PROVIDER` / `FALLBACK_TEXT_MODEL` / `FALLBACK_VISION_MODEL` | — | backup model; off without its key |
| `MAX_FILES_PER_REPORT` | `10` | several photos/PDFs of one report in one upload |
| `MAX_FHIR_RESOURCES` | `10000` | resources in one FHIR upload (nested Bundles included) |
| `MAX_HEALTH_EXPORT_MB` / `VITALS_PER_TYPE` | `100` / `10` | Apple Health export.zip size limit; readings kept per vital |
| `HEALTH_CARD_VERIFY` / `HEALTH_LINK_RECIPIENT` | `true` / `Medical Records app` | check card signatures; the name given to health-link servers |
| `EMAIL_MIN_INLINE_IMAGE_KB` | `50` | smaller inline pictures in an email are not read |
| `WHATSAPP_ENABLED` (+ `WHATSAPP_VERIFY_TOKEN`, `WHATSAPP_APP_SECRET`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_RESULT_URL`, `WHATSAPP_REPLY`) | `false` | the WhatsApp webhook; on hold for legal review |
| `TEXT_EFFORT` / `VISION_EFFORT` | `low` / `medium` | thinking depth |
| `LLM_SERVER_FALLBACKS` | `true` | Sonnet/Opus 5.5 server-side fallback |
| `LLM_TIMEOUT_SECONDS` / `LLM_MAX_RETRIES` | `60` / `3` | SDK backoff on 429/5xx |
| `VISION_BATCH_PAGES` / `LLM_CONCURRENCY` | `4` / `4` | |
| `INCLUDE_RAW_TEXT` | `true` | vision pages transcribed in the same call |
| `ALLOWED_URL_HOSTS` | `*.amazonaws.com,storage.googleapis.com` | `*.x` = subdomains only |
| `FETCH_TIMEOUT_SECONDS` / `FETCH_MAX_REDIRECTS` | `20` / `3` | same host only; the connection is pinned to the checked address |
| `MAX_FILE_MB` / `MAX_PAGES` / `MAX_IMAGE_MEGAPIXELS` | `20` / `30` / `80` | |
| `MAX_IMAGE_EDGE` / `RENDER_DPI` | `1568` / `300` | image cap sent to the model |
| `DATE_DAY_FIRST` | `false` | |
| `DATE_MONTH_FIRST` | `false` | true in the US copy; cannot be true with `DATE_DAY_FIRST` |
| `CACHE_ENABLED` | `false` | ignored: the service never caches to disk |

## Results

**No real-model results through the service yet** (waiting for API keys). What exists now:

- **Test plan:** `downloaded_test_data/TEST_PLAN.csv` (git-ignored; built by `scripts/datasets/build_test_plan.py`):
  543 documents in 13 groups plus behaviour tests, 433 dev / 110 holdout, 201 real, every answer key ready
  (65 lab reports and 16 discharge medicine lists checked by a person). Summary: `reports/data_stage_final.md`.
- **Runner:** `uv run python -m medrec.eval.plan_run --provider <p> --model <m> [--send-held] --yes`
  (`--dry-run` for the estimate). The wiring check `--mock-truth` scores **100 % on every group and route** and
  23/23 refuse-or-flag files as expected: the pipeline and scorer agree. It is **not** a model result.
- **Targets** to approve before the paid run: `reports/model_test_targets.md`.
- Earlier comparison (Claude plan, ~105 files, not through the service): text accuracy 91–94 % for Gemini 3.5
  Flash-Lite, Haiku, Sonnet and Opus 5.5.

## Limitations (honest list)

- **No real Saudi documents yet.** Saudi coverage is synthetic (generator in `dataset/f0/`) until your own
  collection or the data requests arrive.
- **Most Arabic-body and Hijri coverage is synthetic**, built with one font family and a few layouts. Expect
  real documents to score worse than the synthetic set.
- **Real field truth is still modest:** 50 Egyptian lab reports + 15 ClinOCR pages checked by a person, 50 real
  handwritten prescriptions keyed by the dataset authors (2 spot-checked), 16 discharge medicine lists checked.
- **Licences:** several sources are eval-only (CrelioHealth, MOH and SFDA material) and are never redistributed.
  egypt_labs (CC BY 4.0) and the Kaggle prescriptions (MIT) show patient names: cleared on 2026-12-07 for paid
  model APIs that do not train on the data, never for git.
- **Allergies read from pages are measured on 12 made-up documents only** (`tools/eval_allergies.py`); they
  always need review. The v1 JSON (the default for this testing phase) does not ask for them.
- **Hijri conversion is deferred.** Hijri report dates return `report_date: null`.
- **Handwriting accuracy is unmeasured on real prescriptions.** The synthetic handwriting is a font, not a hand.
- **Arabic table pages almost always go to vision:** PyMuPDF extracts mixed Arabic and number rows in visual
  order, even from well-formed PDFs. This is safe, but costs more than the text branch.
- **The OpenAI and OpenRouter adapters have never run live** (tested against fake clients only). Gemini 4
  Hydrogen answered live on 2026-12-08; Gemini 3.8 Flash timed out (Google overloaded) the same day.
- **The Docker image has not been built** on this machine (no Docker); its requirements and start command were
  load-tested in a clean environment instead.
- **Several photos of one report** must be sent in ONE request (`files`); photos sent one by one are still
  separate documents.

## Team test page

`DEMO_PAGE=true` adds `GET /demo`: send a report and see the JSON in the same tab. Off by default. The page holds
no secret; testers type the access code (the `X-Internal-API-Key` value). Use a separate key for testers.

It is an installable web app (phone: browser menu → "Add to Home Screen" / "Install app"):

- **Upload / scan**: files, or "Scan a page with the camera" (adds pages one by one, in order).
- **Share to app** (Android, once installed): the app appears in the Share menu of WhatsApp, Files, Sehhaty and
  others; the shared files open in the app ready to extract. Tick "Remember on this device" for the code first.
  iPhone does not let web apps into the Share menu: that needs the native app's share extension.
- **Health link / QR**: paste a link, or take a photo of the QR code (decoded on the server, so it works on iPhone).
- **Request my records**: makes a letter (Arabic or English) asking a hospital for a copy of the patient's
  records under the PDPL right of access; print / save as PDF, share or copy. Made on the phone: nothing typed is
  sent. The legal wording needs a lawyer's review before launch.
- **Record a visit** (feature 1, scribe): consent box, record in the browser (microphone) or pick a recording, choose
  the summary language and method A or B. `POST /demo/scribe` runs `services/scribe` in this process with its own
  `SCRIBE_*` settings (stand-in models unless keys are set). "Add medicines to My record" sends the visit's new,
  continued and changed medicines to the My record tab.
- **My record** (layer 1): every report sent in the other tabs is added here (held in the browser tab's memory only;
  a reload clears it). "Build my record" posts them to `POST /demo/build-record`, which runs the layer 1 builder
  (`services/record`) in this process, and shows the timeline, tests over time, medicine history and vitals.
  "Load sample patient" adds a made-up patient (`app/static/sample-patient.json`) that hits every layer 1 rule:
  English/Arabic names merged, a duplicate, a missing date, two values on one day, two units, a dose change.
  "Add saved JSON files" accepts downloaded layer 0 answers. Production calls the record service itself.

The service worker (`/demo/sw.js`) caches nothing; it only passes shared files to the page, in memory. Live
Apple HealthKit / Android Health Connect reading needs the native app (web apps cannot reach them); until then,
the Apple Health export file covers it.

**Patient consent (PDPL):** a document that needs the AI model is processed only when the request carries `X-Patient-Consent` with `ai` (and `abroad` while the provider is outside Saudi Arabia; `AI_PROVIDER_ABROAD=false` for an in-country provider). Otherwise `403 ai_consent_required` and nothing is sent. FHIR, Apple Health and health links are read by code and need no consent. WhatsApp uses `WHATSAPP_CONSENT`. Names and ID numbers in page text are replaced before the model sees it (`DEID_TEXT`, decision D119).
