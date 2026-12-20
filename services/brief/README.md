# Layer 2: Doctor visit brief

Before a doctor visit the patient taps "Prepare for my visit" and picks the dates (last 7, 30, 60 days or custom).
This service turns the patient's Layer 1 record and what the patient typed into a **one-page** brief for the doctor
(Feature 3, D139-D140): reason for the visit, the patient's questions, 3 to 4 suggested questions the patient
approves, allergies and conditions, medicines, results in the window with the result before each, vital signs,
points to check, and the documents cited. With `one_page: false` an appendix follows with every result, medicine,
vital reading, the earlier visits the patient picked and the numbered list of documents.

**Code only.** Selection, order and wording are fixed rules, so the same input always gives the same brief. No
interpretation: no "normal / abnormal", no colours for good or bad, only the flag printed by the lab, with an
arrow and the app's words next to a printed H or L ("↑ Above the lab's range", D145). Tests carry the app's plain
name with the printed name under it. Every fact
shows the number of its source document. Values, units and ranges are copied as printed. Two optional model steps,
both off by default: translating the patient's own typed text, and writing the suggested questions (checked by
code). Stores nothing. Spec: `docs/SPEC_layer2_visit_brief.md` (section 10 for Feature 3).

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
    "pinned_tests": [], "hidden_tests": [], "name": null, "age": null,
    "approved_suggestions": null
  },
  "visits": [ { "date": "2026-09-01", "clinic": "...", "visit_title": "...", "preliminary_assessment": "...",
                "medications": [{"name": "...", "dosage": "...", "context": "prescribed"}],
                "ordered_tests": [{"name": "..."}] } ],
  "options": { "language": "both", "time_window": {"start_date": "2026-11-17", "end_date": "2026-12-17"},
               "one_page": true, "suggest_questions": true, "max_tests": 10, "show_identity": false,
               "translate": true }
}
```

- `confirmed_medications`, `pinned_tests`, `hidden_tests` use the `medication_key` / `test_key` of the record.
- `visits`: only the Feature 1 results the patient picked; the newest 3 are shown (page 2).
- `language`: `en`, `ar` or `both` (default; labels in both languages, values as printed; `ar-en` also means both).
- `time_window`: the dates the patient picked. Each test shows its newest result inside the window and the result
  before it (which may be older); medicines seen or prescribed in the window; the newest vital sign in it. Without
  it: `as_of` (default today) and `period_months` (default 12) as before.
- `one_page` (default true): page 1 only, with the documents it cites at its foot. false: page 1 + appendix.
- `suggest_questions` (default true) and `approved_suggestions`: see "Suggested questions" below.
- Name and age appear only with `show_identity: true`.
- **Draft, off by default (D128):** `show_recorded_allergies_conditions: true` adds a page-1 section "Allergies and
  conditions in the documents (not confirmed by the patient)", built from the record's `allergies` and `conditions`
  (send them in `record`): item, kind, details and status as written ("not stated" when the document gave none),
  last seen, document number. It never merges with what the patient typed, which keeps its own "reported by the
  patient" rows. Allergies stay on page 1 (up to 8): when page 1 is full, conditions (up to 6), test rows and
  translations move to the appendix first; only if the patient's own words still leave no room do allergies move
  too, never all of them, and page 1 says in bold how many are in the appendix. The appendix lists them all. For the doctor review (`tools/make_samples.py` writes
  `draft_recorded_allergies_conditions_*.pdf`); the app should not turn it on until the doctors approve it.

Answer: `{"status": "success", "request_id", "stage", "time_window": {"start_date", "end_date", "label",
"label_ar"}, "language", "brief_sections": {"allergies_and_conditions", "active_medications", "recent_key_labs",
"suggested_questions_for_doctor"}, "suggested_questions": [{"en", "ar", "source", "about"}], "notice", "content":
{...}, "pdf_base64": "...", "pages": 1, "page_count": 1}`. `content` is what the PDF shows (plus the appendix
lists), so the app can show it on screen for the patient to check before sharing; `brief_sections` is the same in
short lines.
Errors: `{status, error_code, message, request_id}`; `nothing_to_show` (422) when there is nothing to put in it.

## Suggested questions (D139)

The first call returns `stage: "preview"` with 3 to 4 `suggested_questions`, and a PDF marked "PREVIEW ... do not
share". The app shows them; the patient keeps, edits or removes each; the app calls again with the same body plus
`patient.approved_suggestions` (the kept ones, `{"en", "ar"}`) and gets `stage: "final"` and the PDF to download or
share, with no model call. An empty list removes the section. `suggest_questions: false` gives a final brief at once.

| Setting | Default | Meaning |
|---|---|---|
| `BRIEF_QUESTIONS_PROVIDER` | `code` | `code`: fixed sentences filled from the facts (a flagged result, a change, an unconfirmed medicine, then general questions). `mock` (tests). `gemini`: the model writes them |
| `BRIEF_QUESTIONS_MODEL` | `gemini-3.5-flash-lite` | Model (`gemini-2.5-flash-lite` is closed to new projects) |
| `BRIEF_GEMINI_PAID_KEY` (or `BRIEF_TRANSLATE_PAID_KEY`) | `false` | Must be `true` for any Gemini call: confirms a paid key whose terms forbid training on the text |

The model sees only the facts on the brief (tests, medicines, allergies, conditions) and the reason for the visit with
names and numbers masked, and only with the patient's `ai` (+ `abroad`) consent. Code checks each question
(`medrec/textcheck.py`): a question, cites facts that exist, every number written in them, no advice, diagnosis or
judgement words unless the facts hold them, no "should", the right language. Failures are dropped and code questions
fill the gap; any error gives code questions. Records that mention cancer, pregnancy, HIV or mental health get code
questions only. Measure with `uv run --extra brief python services/brief/tools/eval_questions.py --provider gemini`
(made-up patients only).

## Page 1 limits

At most `max_tests` results (default 10), 5 unconfirmed medicines, 4 vital signs and 3 points to check; the rest is
in `content.appendix` and page 1 says how many. If page 1 still does not fit one page, rows leave it until it does:
in a one-page brief points to check, vital signs, extra suggested questions and unconfirmed medicines go before
results, and each section says how many are not on the page; with the appendix, results move there first.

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
