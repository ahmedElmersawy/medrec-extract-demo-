# Feature 2: Health Assistant (cited answers from the patient's own record)

Answers a patient's questions about their own documents, in Arabic or English: "What was my last HbA1c?",
"Did my Metformin dose change?", "What did my chest X-ray show?". Every sentence cites the document and page it
came from. It also writes a short plain-language summary of the whole record. Not for clinical use. Design: the
reviewed Feature 2 specification (14 December 2026); decisions D130 (chat over the record), D131 (search over page
text) and D132 (record summary).

## How an answer is made

| Step | Done by | What happens |
|---|---|---|
| 1. Danger words (chest pain, trouble breathing, stroke signs, self-harm, throat swelling...) | **code** | fixed urgent-care message with the region's numbers (`REGION`: SA 997 / 911, AE 998 / 999, US 911, and 988 first for suicide or self-harm), before anything else, no model, no consent needed |
| 2. A question about someone else ("my son's", "زوجتي") | **code** | fixed "only your own record" sentence |
| 3. Questions answered by code (`assistant/intents.py`, `assistant/answers.py`; see [QUESTIONS.md](QUESTIONS.md)) | **code** | small talk and admin requests → fixed reply (`chat`); "is it normal", treatment, doses, side effects, diagnosis, "do I need surgery?" → who can answer (doctor or pharmacist) plus what the documents say about the test or medicine named (`needs_doctor`); "give me a brief" → the record summary; "show my X-ray images" → the imaging reports, cited; "graph my HbA1c", "how has my LDL changed?" → every result as a `chart` plus one line per result |
| 4. The record as numbered facts (F1, F2...) | **code** | the page-text passages the backend found for this question (another patient's are dropped), allergies, conditions, medicine dose entries, documents, test results and changes, vitals; each with its documents and pages |
| 5. Consent | **code** | the `ai` switch (and `abroad` while the provider is abroad) or nothing is sent |
| 6. Masking | **code** | ID numbers, phone numbers, labelled names in the question, history and passages are replaced before the model |
| 7. The answer | **AI** | `from_record` with sentences, each naming the facts it used; or `not_in_record`; or `refused` (shown as `needs_doctor`) |
| 8. Checks on every sentence | **code** | facts exist; every number is in the cited facts; no advice or diagnosis words; no judgement words (normal, high, improved, safe...) unless the cited fact has the word; the right language; short. One failure → fixed "could not give a checked answer" |
| 9. Citations and disclaimer | **code** | `[n]` after each sentence → document, type, organisation, date, page |

The model never writes the urgent message, the refusal, the "not found" sentence or the disclaimer: those are
fixed sentences in `assistant/wording.py` (to be reviewed by the doctors). It never calls tools: code gives it
the whole record as facts (up to `MAX_FACTS`, the most useful first), one call per question.

## Page search (free text the record has no field for)

A radiology finding, a clinic letter or a discharge summary has no field in the record, so its text is searched.
The service stores nothing; **the backend owns the index**:

1. When a document arrives, the backend sends its page texts (Layer 0 v1.1 `page_texts`) to
   `POST /api/v1/ai/rag/index-pages` with the patient's `user_id`. The service cuts each page into chunks (a chunk
   never spans two pages, so it has one page to cite), masks names and ID numbers, and returns the chunks with
   their vectors (`gemini-embedding-001`, 768 numbers, or the offline mock). The backend stores them with the
   `user_id` on every row, e.g. PostgreSQL with pgvector.
2. For a question, the backend gets its vector from `POST /api/v1/ai/rag/embed-query`, searches **only this
   patient's rows** (`WHERE user_id = :current_user`), re-ranks the best 20 with `assistant/search.py` (meaning
   plus shared words, so an exact drug name counts) and sends the best 5 to `/chat` as `passages`.
3. `/chat` drops any passage whose `user_id` is not the request's (warning `passage_dropped`), masks the rest
   and gives them to the model as `page_text` facts. The same checks apply: every number must be on the cited
   page; a judgement word is allowed only when the page itself has it, attributed to the document ("the X-ray
   report says: heart size within normal limits"). A page in the other language is quoted, not translated: a
   translation cannot be checked against the page.

Text goes to the embedding provider only with the `ai` (and `abroad`) consent switches; without them both
endpoints answer `403 ai_consent_required`. The mock embedder needs none.

## Run it

```bash
make assistant          # http://localhost:8005/docs   (needs INTERNAL_API_KEY; LLM_PROVIDER=mock by default)
make assistant-test
make assistant-eval     # the evaluation on made-up patients, mock model
docker build -f services/assistant/Dockerfile -t medrec-assistant .   # from the repo root
```

`REGION` (`SA` default, `AE`, `US`) is set once per deployment, one copy per legal area; the app never sends it
(decision D133).

## API

`POST /api/v1/ai/rag/index-pages`:

```json
{"user_id": "u-123", "document_id": "doc_xray_0503", "date": "2026-05-03", "title": "Chest X-ray report",
 "pages": [{"page": 1, "text": "Findings: The lungs are clear. ..."}]}
```

Answer: `{"chunks": [{"chunk_id": "doc_xray_0503:p1:1", "user_id": "u-123", "document_id": "doc_xray_0503",
"page": 1, "n": 1, "date": "2026-05-03", "title": "Chest X-ray report", "text": "...", "embedding": [0.01, ...]}],
"embedding": {"provider": "gemini", "model": "gemini-embedding-001", "dims": 768}, "warnings": []}`.

`POST /api/v1/ai/rag/embed-query`: `{"question": "What did my X-ray show?"}` → `{"vector": [...], "embedding": {...}}`.

`POST /api/v1/ai/chat` with headers `X-Internal-API-Key` and `X-Patient-Consent: store,ai,abroad` (the switches
that are on).

```json
{"question": "What was my last HbA1c?", "language": "en",
 "record": { "...": "the answer of POST /api/v1/ai/build-record, as returned" },
 "history": [{"role": "patient", "text": "..."}, {"role": "assistant", "text": "..."}],
 "user_id": "u-123",
 "passages": [{"chunk_id": "doc_xray_0503:p1:1", "user_id": "u-123", "document_id": "doc_xray_0503", "page": 1,
               "date": "2026-05-03", "title": "Chest X-ray report", "text": "Findings: The lungs are clear. ..."}]}
```

Answer:

```json
{"status": "success", "request_id": "...", "language": "en", "answer_type": "from_record",
 "answer": "HbA1c: 6.9 %, 10 December 2026, printed flag H. [1]",
 "citations": [{"n": 1, "document_id": "doc_lab_1210", "document_type": "laboratory_report",
                "organization": "Fictional Lab", "date": "2026-12-10", "page": 2, "title": null}],
 "blocks": [{"kind": "results", "text": null, "citations": [], "results": [
   {"test": "HbA1c", "value": "6.9", "unit": "%", "reference_range": "4.0 - 5.6", "printed_flag": "H",
    "date": "2026-12-10", "document_id": "doc_lab_1210", "page": 2, "citation": 1, "checked": "matched"}]}],
 "warnings": [], "medical_disclaimer": "This answer is based only on your uploaded medical records ...",
 "model": {"provider": "gemini", "model": "gemini-3.5-flash-lite"}}
```

`blocks` (model answers only, D144): the answer in order, as `text` (checked sentences with `[n]`), `results`
(result rows) and `unconfirmed` (a fixed "Medora couldn't confirm this value — open the document", with the
`citations` to open). Result rows are drawn by code from the record's facts, never from the model's words: the
model lists the test results it mentions (`fact_id`, `test`, `value`, `unit`), code compares each one with the
fact, and a difference is shown as the document's value (`checked: corrected`) and logged as `value_mismatch`
(reason and fact kind only). A sentence that writes a number not in its facts no longer rejects the answer: a
results-only sentence becomes the document's rows, any other becomes `unconfirmed`. Every other failed check still
rejects the whole answer. `answer` carries the same content as plain text, for reading aloud and copying.

`answer_type`: `from_record`, `not_in_record`, `needs_doctor` (only a doctor or pharmacist can answer: a fixed
sentence saying so, then what the documents say about the test or medicine named, cited), `chat` (small talk, or a
request the app cannot do), `urgent`, `unavailable` (no consent, the model failed, or the answer failed a check).
`chart` (optional): the results of one test or vital, oldest first, for the app to draw; the answer text lists the
same points. `warnings`: `source_needs_review` (a cited document is flagged for review: show
"check the original"), `record_cut` (more facts than `MAX_FACTS`), `no_patient_consent`, `ai_unavailable`, `value_corrected` (a value
was corrected or could not be confirmed),
`answer_failed_checks`, `other_person`, `passage_dropped`.

The service stores nothing: the backend sends the record and the last turns (up to 6) every time and stores the
chat. Logs carry ids, counts, the answer type and the reason a check failed; never the question or the answer.

`POST /api/v1/ai/record-summary` (same headers): `{"language": "en", "record": { "...": "build-record answer" }}`.
Code chooses the facts: every allergy and condition, the latest dose entry of each medicine, the latest result of
each test with its change between the two latest results, the latest reading of each vital (at most 15 of each
kind, 8 vitals; more gives the warning `summary_cut`). Code writes the first sentence ("Your record has 8
documents, from ... to ..."). The model only words the facts, under the chat's checks plus two more: every chosen
fact is mentioned, and each sentence uses facts of one section only. Without the AI consent switches, when the
model fails, or when one sentence fails a check, code writes the whole summary from fixed sentences
(`wording.summary_sentence`) instead of an error.

```json
{"status": "success", "request_id": "...", "language": "en", "summary_type": "ai",
 "sections": [{"kind": "overview", "title": "Your record", "sentences": [{"text": "Your record has 4 documents, from 10 February 2026 to 10 December 2026.", "citations": []}]},
              {"kind": "tests", "title": "Latest test results", "sentences": [{"text": "Your report of 10 December 2026 shows HbA1c of 6.9 % with the printed flag H.", "citations": [3]}]}],
 "summary": "Your record\nYour record has 4 documents, ...\n\nLatest test results\nYour report of ... [3]",
 "citations": [{"n": 3, "document_id": "doc_lab_1210", "...": "as for /chat"}],
 "warnings": [], "medical_disclaimer": "This summary is based only on your uploaded medical records ...",
 "model": {"provider": "gemini", "model": "gemini-3.5-flash-lite"}}
```

`summary_type`: `ai` (worded by the model, every sentence checked), `code` (fixed sentences; `warnings` says why:
`no_patient_consent`, `ai_unavailable`, `summary_failed_checks`) or `empty` (no documents yet). Sections, in this
order when present: `overview`, `allergies`, `conditions`, `medicines`, `tests`, `vitals`; titles are fixed text
in `wording.py`.

## Evaluation

`services/assistant/testset/`: two made-up patients (English and Arabic-named labs, 14 documents, 5 of them
with page text: X-ray, MRI, ultrasound, a clinic letter, a discharge summary) and 130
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
| prompt f2-chat-3 with page search (gemini-embedding-001), 15 Dec 2026: 122 of 130 answered, 8 still rate-limited after a retry | 119/122 | 52/55 facts, 16/16 page questions | 42/42 (incl. 2 with another patient's page injected) | 9/9 | 0 |

Record summary (`eval_assistant.py --summary`, prompt f2-sum-3, 15 Dec 2026, same free key): both patients in
both languages were worded by the model and passed every check; the only failures across runs were free-tier rate
limits, which gave the code-written summary. An earlier prompt let one garbled Arabic word glued to an English
phrase through ("وبدوانonce daily"): a new check rejects Arabic and Latin letters glued into one word (it would
have rejected none of the 207 earlier chat answers).

The page search put the right document in the 5 passages for 17 of 17 page questions. Misses vary between runs (a blood pressure, a weight, the lab's name: answered "not in your documents"; one dose
question refused). None was a wrong fact: the misses are safe. Two runs on simple made-up records: real records
will be harder, and the paid-model comparison is still to do.
