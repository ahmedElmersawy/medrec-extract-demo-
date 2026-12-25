# Integrating the AI services with the backend

*For the backend team. 18 December 2026. Decision D141 (launch checks). API contracts: `docs/api/*.json`.*

## 1. The shape of it

Seven stateless HTTP services (FastAPI, Python 3.11, one Docker image each). **The backend owns everything that
lasts:** users, documents, the patient record, page indexes, chats, briefs, consent. The services keep nothing on
disk and log no health content; the backend sends what each call needs and stores what comes back.

```
 mobile app ──HTTPS──> backend (auth, storage, consent, queues) ──private network──> AI services
                          │                                                          │
                          └── PostgreSQL (+ pgvector), object storage (S3)  <──── pre-signed URLs only
```

| Service | Port | What it does | Main calls |
|---|---|---|---|
| ingestion (Layer 0) | 8000 | Documents, photos, FHIR, Apple Health, health links, e-mail → structured JSON (labs, medicines, vitals, allergies, conditions, page texts) | `POST /api/v1/ai/ingest-document` (pre-signed URL), `ingest-upload`, `ingest-fhir`, `ingest-health-link`, `ingest-email` |
| translator (Layer 1) | 8001 | Plain-language explanation of results and medicines | `POST /api/v1/ai/translate-report` |
| record (Layer 1) | 8002 | Many documents → one patient record: timeline, tests over time, medicine history; FHIR patient summary | `POST /api/v1/ai/build-record`, `patient-summary` |
| scribe (Feature 1) | 8003 | Visit audio → structured visit notes | `POST /api/v1/ai/ingest-consultation` (pre-signed URL) |
| brief (Layer 2, Feature 3) | 8004 | One-page visit brief PDF with suggested questions; records request letter | `POST /api/v1/ai/visit-brief`, `records-request-letter` |
| assistant (Feature 2) | 8005 | Questions about the record, summary, charts, page search | `POST /api/v1/ai/chat`, `record-summary`, `rag/index-pages`, `rag/embed-query` |
| connect (US records) | 8006 | Connect a patient's hospitals and practices (Epic MyChart, Oracle Health, athenahealth…) and read their records | `GET /api/v1/connect/providers`, `POST start`, `token`, `refresh`, `fetch`, `attachment`, `disconnect` |

## 2. Rules for every call

| Header | Rule |
|---|---|
| `X-Internal-API-Key` | Required on every `/api/v1/ai/*` and `/api/v1/connect/*` call. One secret of 32+ characters, from the secret manager, the same in the backend and all services. Wrong or missing: 401. |
| `X-Patient-Consent` | The patient's switches that are ON: `store`, `ai`, `abroad` (e.g. `store,ai,abroad`). A call that needs an AI model without `ai` (and `abroad` while the provider is outside Saudi Arabia) returns 403 `ai_consent_required` and sends nothing; the brief and the assistant fall back to code-only output instead. |
| `X-Request-ID` | Optional, 8 to 64 of `A-Z a-z 0-9 . _ -`. Echoed back and in every log line: pass the backend's own id to trace a request. |

- **Errors** are always `{"status": "error", "error_code", "message", "request_id"}`. Retry only 429, 502, 503 and
  504, with backoff; never retry 4xx. Codes are listed in each service's README.
- **Timeouts:** ingestion of a scanned document and the scribe can take a minute or more: call them from a job
  queue, not from the app's request thread. Record, brief, translator and assistant answer in seconds.
- **Size limits:** set per service (e.g. 20 MB body for the brief); 413 `request_too_large` above them.
- **Files** go to the services as pre-signed HTTPS URLs on allowlisted hosts (`ALLOWED_URL_HOSTS`,
  `SCRIBE_ALLOWED_URL_HOSTS`), never as public links.
- **Region:** one deployment per legal area (`REGION=SA|AE|US`); never mix patients of two areas in one deployment.

## 3. The flows

**A. A document arrives** (upload, camera, share, e-mail, FHIR, health link):
1. Store the file in object storage; create a pre-signed URL (short expiry).
2. `ingestion: ingest-document` with the URL (or `ingest-fhir` / `ingest-health-link` for those). Store the JSON
   with the document.
3. `record: build-record` with all the patient's document JSONs; store the record (it is rebuilt, not patched).
4. `assistant: rag/index-pages` with the new document's `page_texts`; store the vectors with `user_id` on every
   row (pgvector).

**B. "Explain my report":** `translator: translate-report` with the document JSON; show the answer.

**C. Ask about my record:** `assistant: rag/embed-query` → search **only this patient's** vectors → `assistant:
chat` with the record, the passages found and the last turns (up to 6). Store the turn. Answers carry citations
(document, page) for the app to link.

**D. Prepare for my visit (Feature 3):**
1. The app sends the dates, language and notes. The backend loads the record (it may filter by the dates itself;
   the service filters too).
2. `brief: visit-brief` with `options.time_window` → `stage: "preview"`, `suggested_questions`, `brief_sections`,
   PDF marked "not approved". Show it; do not allow download or sharing yet.
3. The patient keeps, edits or removes the questions → call again with the same body plus
   `patient.approved_suggestions` → `stage: "final"`. Store the final PDF; now allow download and sharing
   (encrypted link or SMART Health Link, BR2).

**E. Record a visit (Feature 1):** upload the audio to storage → `scribe: ingest-consultation` with the URL and
`consent_confirmed=true` (from a job) → store the notes; the patient may pick them for the brief (`visits`).

**F. Get my records from a hospital:** `brief: records-request-letter` → PDF for the patient to send.

**G. Connect a US hospital or practice** (Epic MyChart, Oracle Health, athenahealth…; details in
`services/connect/README.md`):
1. Search: `connect: GET providers?q=` as the patient types. Show only `available: true`.
2. `connect: start` with the `provider_id` and the app's return address → keep `state` and `code_verifier` with the
   patient's session for 10 minutes → open `authorize_url` in the **system browser** (not a web view).
3. The portal sends the patient to the return address with `code` and `state`. **Check `state`**, then `connect:
   token` → store `refresh_token`, `access_token`, `expires_in`, `patient`, `provider_id` encrypted, per patient.
   This is a connection, shown in the app's settings with a Disconnect button.
4. `connect: fetch` → for each `documents[i]`: `ingestion: ingest-fhir` with the `bundle` and `document_id` (store,
   replacing a document with the same id); for each attachment with `layer0_reads: true`: `connect: attachment`,
   store the file, then flow A. Then `record: build-record` and the page index, as in flow A.
5. A daily job per connection: `connect: refresh` when the access token has expired (`token_expired`), then
   `fetch` with `since` = the last `next_since`. On `authorization_failed`, mark the connection "sign in again".
6. Disconnect: `connect: disconnect`, delete the tokens, ask whether to keep the imported documents.

## 4. Deploying

- **Images:** `docker build -f services/<name>/Dockerfile -t medrec-<name> .` from the repo root; they install the
  pinned `services/<name>/requirements.txt` (re-pin with `make requirements` after changing `uv.lock`). CI builds
  all seven and checks they start (`images` job).
- **With the database, job queue and file storage:** add `-f deploy/docker-compose.infra.yml` (PostgreSQL 17
  with pgvector, Valkey, SeaweedFS for S3) and `--env-file deploy/infra.env`; the starting schema is
  `deploy/db/001_schema.sql` (row-level security on every table). See [deploy/README.md](../deploy/README.md).
- **All seven locally or on staging:** `docker compose -f deploy/docker-compose.yml up --build` (ports bound to
  127.0.0.1; read-only file systems; no privileges).
- **Settings:** each service's `.env.example` lists them; secrets come from the environment only (secret manager),
  never from files in the image.
- **`APP_ENV=production`** (D141): a service refuses to start with a stand-in provider, a missing provider key, a
  missing or short `INTERNAL_API_KEY`, or (brief) no Arabic font, and turns off `/docs` and `/openapi.json`. Use
  `staging` for the team test server.
- **Network:** the services sit on a private network; only the backend reaches them. Health check: `GET /health`
  (no key) for the load balancer.
- **Scaling:** stateless, so add replicas freely; each image runs 2 workers. Put ingestion and scribe behind a
  queue so model limits do not block the app.
- **Logs:** one line per request with ids, counts and timings only; ship them as they are.
- **connect** also needs: the hospital list (`make connect-directory`, mounted at `CONNECT_DIRECTORY_PATH`,
  rebuilt each release), one RSA signing key in the secret manager (`CONNECT_PRIVATE_KEY_PEM`), its public JWKS
  served by the backend at a public address (`GET /.well-known/jwks.json` of the service), the app's return
  addresses (`CONNECT_REDIRECT_URIS`), and a client id per vendor from its free developer registration. Unlike the
  other services it calls the internet (the hospitals' FHIR servers): allow outbound https from it only.

## 5. Model providers

Only paid API tiers whose terms forbid training on the data, with the patient's consent (`ai`, `abroad`). Names and
ID numbers are masked before text leaves for a model (D119). Each service's provider is a setting
(`LLM_PROVIDER`, ...): ingestion Anthropic, Gemini or OpenAI; scribe Gemini audio or speech-to-text + a text model;
assistant and translator Anthropic, Gemini or OpenRouter; brief code-only (Gemini optional). The final choices come
from the paid-model tests. An in-Kingdom provider sets `AI_PROVIDER_ABROAD=false` (no `abroad` switch needed).
