# Layer 0 handover: document ingestion service

For the backend team and the layer 1–4 builders. Service code and full reference: `services/ingestion/`
(README). Status on 2026-12-09: feature-complete for the MVP spec; **the production model is not chosen yet**
(paid comparison waits for API keys).

## 1. What you call

| Endpoint | Use |
|---|---|
| `POST /api/v1/ai/ingest-document` | Backend: JSON `{"file_url": "<pre-signed https URL>", "document_id": "..."}`. Hosts must be on `ALLOWED_URL_HOSTS`. Synchronous. |
| `POST /api/v1/ai/ingest-upload` | Multipart `file`, or repeated `files` for **one report sent as several photos/PDFs** (page order = upload order). |
| `GET /health` | Liveness + which provider/models are configured. |

Every `/api/v1/ai/*` call needs the header `X-Internal-API-Key`. Formats: PDF (digital, scanned, mixed),
JPEG, PNG, WEBP, TIFF (multi-page fax), HEIC, AVIF, Word `.docx`. Limits: 20 MB, 30 pages, 80 MP per image,
10 files per report.

## 2. Which JSON to store: use profile `v1.1`

Pass `?profile=v1.1` (or set `RESPONSE_PROFILE=v1.1`). The spec's `v1` JSON drops fields the next layers need:

| Field (v1.1) | Needed by |
|---|---|
| `labs[].flag` (printed H/L/*, never computed by the model) and `labs[].reference_range` | Layer 1 plain-language translator |
| `labs[].page`, `medications[].page`, `routes[]` | Layer 3 cited chat (where a value came from) |
| `report_date` (ISO, only when unambiguous) + `report_date_original` (as printed) | Layer 2 timeline |
| `needs_review`, `review_reasons`, `warnings` | Review queue; never show unreviewed flagged values as fact |
| `raw_text` | Search / indexing |
| `page_texts` (`[{page, text}]`, with `include_raw_text`) | Feature 2 page search: send to the assistant's `/rag/index-pages` (D131) |

Rules that do not change: values are copied **as printed** (`"<0.5"`, `"١٣٫٥"`), no unit or Hijri conversion,
no normal/abnormal judgement. Store the original file, this extracted JSON and any later AI interpretation
**separately**.

## 3. Errors

Same shape everywhere: `{"status": "error", "error_code", "message", "request_id"}`; messages never contain
document text or the URL. Codes and HTTP statuses: README "Errors". Show the user the message for 4xx (they can
fix it: password, wrong file type, too many pages); retry 502/504 later.

## 4. Running it

- Docker: `cd services/ingestion && cp .env.example .env && docker compose up --build`. Give ≥ 1.5 GB RAM for
  the default 2 workers. Read-only filesystem, no disk writes (tested).
- Keys and models only from the environment (`.env.example` lists every variable). Set a backup model
  (`FALLBACK_PROVIDER`, `FALLBACK_TEXT_MODEL`, `FALLBACK_VISION_MODEL`) on a different provider.
- Logs carry IDs, timings, page counts, routes, token counts and error codes only: never text, names, URLs or
  values.

## 5. Status (product scheme of 2026-12-09)

Layer 0 is "Vision / OCR LLM: Data Ingestion (PDF, Images, DOCX, FHIR → JSON)". PDF, images and DOCX are
built and tested; the only step left for them is choosing the model. **FHIR input (JSON) is built** (2026-12-09):
read by code without a model, same JSON, `extraction_method: "fhir_structured"`, on the upload endpoint, the URL
endpoint and a new `POST /api/v1/ai/ingest-fhir` (JSON body). Details and mapping table: service README,
"FHIR input".

**Intake channels (2026-12-09)**, from the patient-data intake report, all built and tested with made-up data:
Apple Health export.zip (vitals + clinical records), SMART Health Links / Cards and QR photos
(`/ingest-health-link`), email forwarding for any inbound-email provider (`/ingest-email`), a WhatsApp Business
webhook (built but OFF, on hold for legal review), and the test page as an installable web app (camera scan,
Android "Share to app", records request letter). The v1.1 JSON gained `vitals[]` (the v1 JSON is unchanged) and
new `extraction_method` values `fhir_structured`, `apple_health_export`, `health_link`. Service README,
"Other intake channels".

Team test page: run with `DEMO_PAGE=true` and open `/demo` (upload a file, see the JSON). The page asks for
the access code (the internal key); use a separate code for testers.

## 6. Still open before production

| Item | Owner |
|---|---|
| Choose the model (paid comparison, targets in `reports/model_test_targets.md`), then tune the review flag | AI team, after keys |
| Final score on the 109 locked holdout documents | AI team, with the owner's OK |
| Build the Docker image once and a short load test with the real model | AI / DevOps |
| Freeze this JSON contract (v1.1) with the backend | Backend + AI |
| Provider data terms (no retention / no training, DPA) and PDPL check for sending documents abroad | Owner / legal |
| Replace exposed development keys (Kaggle, Gemini, internal key) | Owner |
| FHIR / health links: test with real exports and a real SMART Health Link; FHIR XML not read | AI team |
| Health cards: check issuers against a trusted list (e.g. the VCI directory) | AI team |
| Email intake: pick the provider and domain, map each address to a user in the backend | Owner + backend |
| WhatsApp bot: legal sign-off on Meta's health-data policy before `WHATSAPP_ENABLED=true` | Owner / legal |
| Request letter: lawyer review of the PDPL wording | Owner / legal |
| Native app: iPhone share extension, live HealthKit / Health Connect reading | App team |

Deferred by the spec (not layer 0 MVP): Hijri → Gregorian, LOINC codes, unit conversion, review workflow UI,
async/callback processing. (FHIR input moved into layer 0 scope and is built, see section 5.)
