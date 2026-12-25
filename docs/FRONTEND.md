# What the app screens get from the AI services

*For the mobile and web team. 18 December 2026. The app never calls the AI services directly: it calls the
backend, which calls them (docs/INTEGRATION.md) and passes these fields through. Exact fields: `docs/api/*.json`.
A working reference of every screen: the Medora app prototype in [medora-app/](../medora-app/README.md) (all screens, English and Arabic); the AI service fields alone: the team test page (`/demo`, file `services/ingestion/app/static/demo.html`).*

## Rules for every screen

- **Arabic and English.** Every service answers in `ar`, `en` (and the brief also `both`). Set `dir="auto"` on any
  text that comes back: values, test and medicine names are kept as printed, so Arabic and Latin mix.
- **Nothing is judged.** The services never say normal / abnormal, good / bad. Show the lab's printed flag (`flag`)
  as plain text; do not colour it red or green.
- **Citations.** Facts carry the document (and page) they came from. Make them tappable: open the document at that
  page.
- **Consent first.** Three switches the patient sets once (and can change): `store` (keep my records), `ai` (AI
  may read my data), `abroad` (AI provider outside Saudi Arabia). Without `ai`, AI features show their code-only
  result or a "turn on AI to use this" message (`error_code: ai_consent_required`, 403).
- **Errors** are `{status: "error", error_code, message}`. Show a friendly line per `error_code`; never show
  `message` text from a 5xx to the patient.
- **"Needs review"** (`needs_review: true`, `review_reasons`): the document was hard to read. Show a small notice
  "check these values against your original".

## Screens

| Screen | Backend calls (AI service) | Show |
|---|---|---|
| **Add a document** (upload, camera, share, e-mail, FHIR file, health link / QR) | ingestion, then record and page index | Progress (scans can take a minute: show "reading your document"), then document type, date, organization and what was found: `labs`, `medications`, `vitals`, `allergies`, `conditions`. |
| **Explain my report** | translator `translate-report` | `overview`, then per lab and medicine its plain-language text; `content_label` ("written by AI") and `disclaimer` always visible. |
| **My record** | record `build-record` | `tests` (each with all results over time, `latest`, `change`), `medications` (dose history), `vitals`, `allergies`, `conditions`, `documents`. `review_reasons` as a notice. |
| **Ask about my record** (chat) | assistant `chat`, `record-summary` | `blocks` when present (`text` with citation chips; `results` as result rows from the documents, each with its `citation`; `unconfirmed` as a note with links to its sources), else `answer` text (keep line breaks), `citations` as chips, and by `answer_type`: `from_record` normal; `needs_doctor` show as "a question for your doctor" with the cited facts; `urgent` red banner with the emergency number, always on top; `chat` plain; `not_in_record` / `unavailable` grey. If `chart` is present draw a line chart: `points` oldest first (`date`, `number`), the printed `reference_range` as a grey band, no colours for good or bad. |
| **Record a visit** | scribe `ingest-consultation` | `visit_title`, `chief_complaint`, `preliminary_assessment`, `medications` (with prescribed / changed / stopped), `ordered_tests`, `lifestyle_and_followup`; `unverified_items` marked "check with your doctor"; `explanations` (AI, labelled). |
| **Prepare for my visit** (Feature 3) | brief `visit-brief` | Step 1: dates (last 7 / 30 / 60 / 90 days or custom), language, reason, questions, medicines I take now. Step 2 (preview, `stage: "preview"`): `brief_sections` and the PDF (it says "preview"); each of `suggested_questions` with keep / edit / remove. **No download or share in this step.** Step 3: send the kept ones as `approved_suggestions` → `stage: "final"` → download, share, show to the doctor. |
| **Connect your health records** (US) | connect `providers`, `start`, `token`, `fetch` (through the backend) | A card "Connect your health records" with the vendor logos (Epic MyChart, athenahealth, Oracle Health) → search as the patient types (`name`, `vendor_name`, `matched_place` such as "Example General Hospital, Boston, MA", `states`); only `available` ones → **Connect** opens the portal sign-in in the system browser → back in the app: "Connected to <name>", progress while records come in, then the new documents in My record. Settings lists each connection with its last update and **Disconnect**. States: sign-in cancelled, "sign in again" (`authorization_failed`), hospital not answering (`provider_unavailable`). |
| **Ask a hospital for my records** | brief `records-request-letter` | The PDF letter to send; a note that the wording is a draft until the lawyer approves it (`notice`). |

## States every AI screen needs

Loading (with a cancel), success, empty ("nothing found in your documents"), no consent, error with retry, and
offline. The test page shows each of them.
