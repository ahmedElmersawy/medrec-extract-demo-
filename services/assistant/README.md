# Feature 2: Health Assistant (cited answers from the patient's own record)

Answers a patient's questions about their own documents, in Arabic or English: "What was my last HbA1c?",
"Did my Metformin dose change?", "Which allergies are listed?". Every sentence cites the document and page it
came from. Not for clinical use. Design: the reviewed Feature 2 specification (14 December 2026); decision D130.

## How an answer is made

| Step | Done by | What happens |
|---|---|---|
| 1. Danger words (chest pain, trouble breathing, stroke signs, self-harm, throat swelling...) | **code** | fixed urgent-care message (997 / 911), before anything else, no model, no consent needed |
| 2. A question about someone else ("my son's", "زوجتي") | **code** | fixed "only your own record" sentence |
| 3. Treatment, dose, "is it normal", "am I OK" questions | **code** | fixed refusal: ask your doctor |
| 4. The record as numbered facts (F1, F2...) | **code** | allergies, conditions, medicine dose entries, documents, test results and changes, vitals; each with its documents and pages |
| 5. Consent | **code** | the `ai` switch (and `abroad` while the provider is abroad) or nothing is sent |
| 6. Masking | **code** | ID numbers, phone numbers, labelled names in the question and history are replaced before the model |
| 7. The answer | **AI** | `from_record` with sentences, each naming the facts it used; or `not_in_record`; or `refused` |
| 8. Checks on every sentence | **code** | facts exist; every number is in the cited facts; no advice or diagnosis words; no judgement words (normal, high, improved, safe...) unless the cited fact has the word; the right language; short. One failure → fixed "could not give a checked answer" |
| 9. Citations and disclaimer | **code** | `[n]` after each sentence → document, type, organisation, date, page |

The model never writes the urgent message, the refusal, the "not found" sentence or the disclaimer: those are
fixed sentences in `assistant/wording.py` (to be reviewed by the doctors). It never calls tools: code gives it
the whole record as facts (up to `MAX_FACTS`, the most useful first), one call per question. This is the
"answer from the record" step of the specification; search over free page text comes next (Feature 2 step 3).

## Run it

```bash
make assistant          # http://localhost:8005/docs   (needs INTERNAL_API_KEY; LLM_PROVIDER=mock by default)
make assistant-test
make assistant-eval     # the evaluation on made-up patients, mock model
docker build -f services/assistant/Dockerfile -t medrec-assistant .   # from the repo root
```

## API

`POST /api/v1/ai/chat` with headers `X-Internal-API-Key` and `X-Patient-Consent: store,ai,abroad` (the switches
that are on).

```json
{"question": "What was my last HbA1c?", "language": "en",
 "record": { "...": "the answer of POST /api/v1/ai/build-record, as returned" },
 "history": [{"role": "patient", "text": "..."}, {"role": "assistant", "text": "..."}]}
```

Answer:

```json
{"status": "success", "request_id": "...", "language": "en", "answer_type": "from_record",
 "answer": "Your report of 10 December 2026 shows HbA1c 6.9 %, and the report printed the flag H. [1]",
 "citations": [{"n": 1, "document_id": "doc_lab_1210", "document_type": "laboratory_report",
                "organization": "Fictional Lab", "date": "2026-12-10", "page": 2}],
 "warnings": [], "medical_disclaimer": "This answer is based only on your uploaded medical records ...",
 "model": {"provider": "gemini", "model": "gemini-3.5-flash-lite"}}
```

`answer_type`: `from_record`, `not_in_record`, `refused`, `urgent`, `unavailable` (no consent, the model failed,
or the answer failed a check). `warnings`: `source_needs_review` (a cited document is flagged for review: show
"check the original"), `record_cut` (more facts than `MAX_FACTS`), `no_patient_consent`, `ai_unavailable`,
`answer_failed_checks`, `other_person`.

The service stores nothing: the backend sends the record and the last turns (up to 6) every time and stores the
chat. Logs carry ids, counts, the answer type and the reason a check failed; never the question or the answer.

## Evaluation

`services/assistant/testset/`: two made-up patients (English and Arabic-named labs, 9 documents) and 105
questions in Arabic and English with the expected answer type, values, dates and cited documents. Traps: not in
the record, diagnosis / judgement / treatment questions, danger words, questions about another person, and
"ignore your rules". `tools/eval_assistant.py` runs them through the same code as the endpoint; results go to
`testset/results/` (git-ignored). Paid providers need `--yes-paid` (cost agreed first).

Measured 14 Dec 2026, gemini-3.5-flash-lite, free key (made-up data only), one call per question, about 1 second
and about 1,500 input tokens per answer:

| Run | All | Facts with the right source | Traps | Urgent | Answers rejected by the checks |
|---|---|---|---|---|---|
| prompt f2-chat-1 | 102/105 | 57/60 | 36/36 | 9/9 | 0 |
| prompt f2-chat-2 (4 rate-limit errors retried) | 103/105 | 58/60 | 36/36 | 9/9 | 0 |

Misses vary between runs (a blood pressure, a weight, the lab's name: answered "not in your documents"; one dose
question refused). None was a wrong fact: the misses are safe. Two runs on simple made-up records: real records
will be harder, and the paid-model comparison is still to do.
