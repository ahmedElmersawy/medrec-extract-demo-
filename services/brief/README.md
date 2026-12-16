# Layer 2: Doctor visit brief

Before a doctor visit the patient taps "Prepare for my visit". This service turns the patient's Layer 1 record and
what the patient typed into a short brief for the doctor: page 1 is the summary (reason for the visit, questions,
medicines, recent results with the change over time, vital signs, points to check); the appendix holds every
result, medicine, vital reading, the earlier visits the patient picked and the numbered list of documents.

**Code only.** Selection, order and wording are fixed rules, so the same input always gives the same brief. No
interpretation: no "normal / abnormal", no colours for good or bad, only the flag printed by the lab. Every fact
shows the number of its source document. Values, units and ranges are copied as printed. The one optional model
step is translating the patient's own typed text (off by default). Stores nothing. Spec:
`docs/SPEC_layer2_visit_brief.md`.

## Run it

```bash
uv sync --extra brief    # reportlab, arabic-reshaper, python-bidi
make brief               # http://localhost:8004/docs   (needs INTERNAL_API_KEY in the environment)
make brief-test          # 15 made-up patients + API checks
make brief-samples       # sample PDFs -> services/brief/samples/ (git-ignored)
docker build -f services/brief/Dockerfile -t medrec-brief .    # from the repo root
```

The PDF needs a font with Latin and Arabic letters: DejaVu Sans (Linux, installed in the Docker image) or Arial
(macOS, Windows). Set `BRIEF_FONT_REGULAR` / `BRIEF_FONT_BOLD` to use another. No such font: the call fails.

`REGION` (`SA` default, `AE`, `US`; one per deployment) sets the records request letter's legal basis: the data
protection law in the Gulf, the HIPAA right of access in the US (on US Letter paper). Decision D133.

## API

`POST /api/v1/ai/visit-brief` with header `X-Internal-API-Key`. Add `?format=pdf` to get the PDF file only.

```json
{
  "record": { "...": "the Layer 1 answer of /api/v1/ai/build-record, as returned" },
  "patient": {
    "reason": "Diabetes follow-up", "symptoms": "Tired in the morning",
    "questions": ["Should I repeat HbA1c?"], "allergies": "Penicillin", "conditions": null,
    "confirmed_medications": ["metformin 500mg"], "other_medications": ["Vitamin D drops"],
    "pinned_tests": [], "hidden_tests": [], "name": null, "age": null
  },
  "visits": [ { "date": "2026-09-01", "clinic": "...", "visit_title": "...", "preliminary_assessment": "...",
                "medications": [{"name": "...", "dosage": "...", "context": "prescribed"}],
                "ordered_tests": [{"name": "..."}] } ],
  "options": { "language": "both", "as_of": null, "period_months": 12, "max_tests": 10,
               "show_identity": false, "translate": true }
}
```

- `confirmed_medications`, `pinned_tests`, `hidden_tests` use the `medication_key` / `test_key` of the record.
- `visits`: only the Feature 1 results the patient picked; the newest 3 are shown (page 2).
- `language`: `en`, `ar` or `both` (default; labels in both languages, values as printed).
- Name and age appear only with `show_identity: true`.
- **Draft, off by default (D128):** `show_recorded_allergies_conditions: true` adds a page-1 section "Allergies and
  conditions in the documents (not confirmed by the patient)", built from the record's `allergies` and `conditions`
  (send them in `record`): item, kind, details and status as written ("not stated" when the document gave none),
  last seen, document number. It never merges with what the patient typed, which keeps its own "reported by the
  patient" rows. Allergies stay on page 1 (up to 8): when page 1 is full, conditions (up to 6), test rows and
  translations move to the appendix first; only if the patient's own words still leave no room do allergies move
  too, never all of them, and page 1 says in bold how many are in the appendix. The appendix lists them all. For the doctor review (`tools/make_samples.py` writes
  `draft_recorded_allergies_conditions_*.pdf`); the app should not turn it on until the doctors approve it.

Answer: `{"status": "success", "request_id", "notice", "content": {...}, "pdf_base64": "...", "pages": 2}`.
`content` is what the PDF shows, so the app can show it on screen for the patient to check before sharing.
Errors: `{status, error_code, message, request_id}`; `nothing_to_show` (422) when there is nothing to put in it.

## Page 1 limits

At most `max_tests` results (default 10), 5 unconfirmed medicines, 4 vital signs and 3 points to check; the rest is
in the appendix and page 1 says how many. If page 1 still does not fit one page, rows move to the appendix until it
does.

## Translation (optional)

| Setting | Default | Meaning |
|---|---|---|
| `BRIEF_TRANSLATE_PROVIDER` | `off` | `off`, `mock` (tests, demo) or `gemini` |
| `BRIEF_TRANSLATE_PAID_KEY` | `false` | Must be `true` for `gemini`: confirms a **paid** key whose terms forbid training on the text. The free tier may use it: never send patient text there. |
| `BRIEF_GEMINI_API_KEY` / `GEMINI_API_KEY` | – | The key |
| `BRIEF_TRANSLATE_MODEL` | `gemini-3.5-flash-lite` | Model |

Only the patient's own words are sent (reason, symptoms, questions, allergies, conditions); never results or
medicines. The translation is shown under the original and marked "translated". If it fails, the original is shown
with "translation not available".

**Patient consent (PDPL):** the optional translation runs only when the request carries `X-Patient-Consent` with `ai` and `abroad` (`BRIEF_AI_PROVIDER_ABROAD=false` for an in-country provider). Otherwise the brief is made without the translation. Names and numbers in the patient's text are replaced by placeholders before translation (decision D119).

**Records request letter:** `POST /api/v1/ai/records-request-letter` makes a letter the patient sends a hospital or clinic to ask for a copy of their records (Arabic, English, or both on two pages; `?format=pdf` for the file only). Code only, nothing stored, nothing about the patient logged. The legal wording is a draft until the data-protection lawyer approves it (the response's `notice` says so).
