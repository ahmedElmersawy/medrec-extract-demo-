# Feature 1: visit scribe (audio → JSON). Design notes

Source: "Feature 1 Medical Consultation Scribe Specification" (PDF, December 2026), reviewed on 10 December 2026.
The owner chose the **corrected plan** and **patient's choice** of summary language. Service: `services/scribe`.

## What changed from the PDF, and why

| PDF | Built | Why |
|---|---|---|
| Models Gemini 2.5, gpt-4o-audio-preview | Models are settings only; nothing is hard-coded | gpt-4o-audio-preview is retired; Gemini 2.5 is legacy. The benchmark picks current models. |
| Free tiers (Gemini free, Groq free) | Paid APIs that do not train on data, only | Owner rule for patient data. Free tiers only with made-up audio. |
| Gemini File API for long audio | Audio sent inline in the request (Gemini allows 100 MB) | The File API keeps uploads for 48 hours: breaks zero retention. |
| Approach A cost ≈ audio input only | Cost counts the output too | A writes the whole transcript as output (≈ 6–8k tokens per 15 min). |
| Whisper / Vosk as main STT, on-device STT | Whisper (OpenAI-compatible, e.g. Groq) kept as the cheap baseline; Vosk and on-device dropped | Whisper is weak on Gulf/Egyptian dialects; Vosk Arabic is weaker; on-device Arabic long-form is not reliable. |
| No speakers | Speaker-separated STT (OpenAI diarize, ElevenLabs Scribe); the model assigns doctor / patient | "I took Panadol" (patient) must not become a prescription. |
| No consent | `consent_confirmed=true` is required, else 422 | Recording a person without consent can be a crime in Saudi Arabia (Anti-Cybercrime Law art. 3); lawyer to confirm. |
| Summary and simple terms mixed with facts | Facts and `explanations` are separate; explanations carry a notice | Facts are copied; explanations are written by AI (and may matter for SFDA). |
| No evidence | Every fact carries a short quote from the transcript; code checks the quote is really there | Catches invented items without trusting the model. |
| No review flags | `needs_review`, `review_reasons`, `warnings` like Layer 0 | Same review queue as documents. |
| Medicines: name/dosage/frequency/duration | + route, instructions, context (prescribed, continued, changed, stopped, mentioned) | So Layer 1 can merge them with prescriptions. |

## Decisions

- **S1 Two approaches, one contract.** B = speech-to-text, then a text model. A = one audio model call that writes the
  transcript and the JSON. `SCRIBE_APPROACH` picks; the JSON is the same.
- **S2 Speech-to-text providers (B):** `openai` (default model `gpt-4o-transcribe-diarize`, speakers),
  `elevenlabs` (Scribe, speakers), `openai_compatible` (any Whisper endpoint such as Groq: no speakers → flag
  `speakers_not_separated`), `mock`.
- **S3 Text model providers (B):** `openai_compatible` (OpenAI, OpenRouter, DeepSeek, Gemini's OpenAI endpoint; strict
  JSON schema), `anthropic` (SDK, structured output), `mock`. **Audio model (A):** `gemini` (inline audio, JSON
  schema), `mock`.
- **S4 Copy, never invent.** Unspoken dose / duration / diagnosis = null. Medicine and test names are spelled in
  English when spoken in English inside Arabic speech; everything else as said.
- **S5 Evidence check in code.** Each medicine, test, instruction, complaint and assessment has an `evidence` quote.
  If the quote is not found in the transcript (fuzzy match ≥ 90), the item is removed from the facts and listed in
  `unverified_items` (flag `unsupported_items_removed`). Numbers in a dose that do not appear in the transcript
  (e.g. spoken as words) → flag `number_not_in_transcript`, value kept. A prescription whose quote is in the
  patient's speech → flag `prescription_in_patient_speech`.
- **S6 Explanations.** `patient_summary` and `simplified_terms` in the chosen language (`ar`, `en`, or `auto` = the
  language mostly spoken). Terms not found in the transcript or facts are dropped. Never new advice, never a dose or
  diagnosis that was not said.
- **S7 Privacy.** Audio only in memory, never logged, never stored. Phone numbers, national ID / Iqama numbers,
  e-mails and long digit runs are masked in the transcript and quotes before the text model sees them (B) and in the
  answer (A and B). Logs: ids, counts, seconds, tokens, codes.
- **S8 Formats.** M4A/MP4/AAC, MP3, WAV, OGG/Opus, WebM (Android and browser recordings), FLAC, AMR. Checked by the
  file's bytes, not its name. Limits: 100 MB, 90 minutes (when the provider reports the length).
- **S9 Synchronous** like Layer 0 (a 15-minute visit ≈ 20–60 s). Async/callback later if visits are long.
- **S10 Layer 1 link.** The test page can add a visit's prescribed / continued / changed medicines to "My record".
- **S11 Test set.** Made-up scripts with answer keys (Arabic Gulf, Egyptian, English, code-switching), turned into
  audio with the Mac's voices for wiring checks; real role-played recordings by the team for the model choice.
  Hard gate: **invented medicines or tests = 0**. Then medicine/test recall, dose accuracy, valid JSON,
  seconds per visit, USD per 15 minutes.
- **S12 No paid run without the owner's OK** on the dry-run cost.

## API

- `POST /api/v1/ai/ingest-consultation-upload`: multipart `file`, form `consent_confirmed`, `consultation_id`,
  `language_hint` (ar, en, auto), `summary_language` (ar, en, auto), `include_transcript`.
- `POST /api/v1/ai/ingest-consultation`: JSON `{audio_url, consent_confirmed, consultation_id, language_hint,
  summary_language, include_transcript}`; https URL on `SCRIBE_ALLOWED_URL_HOSTS`, same SSRF rules as Layer 0.
- `GET /health`. Header `X-Internal-API-Key` on `/api/v1/ai/*`. Errors `{status, error_code, message, request_id}`.

## First benchmark (10 December 2026)

Public Sully visits (12 Gulf Arabic, 6 English; no patient data), free Gemini key, judge Gemini 3.5 Flash-Lite.
Report: `reports/Scribe model comparison 10 December 2026.pdf`; tools `services/scribe/tools/whisper_local.py`,
`bench_sully.py`, `judge_sully.py`, `sully_report.py` (data and answers in `downloaded_test_data/`, git-ignored).

- Arabic: approach A with Gemini 3.5 Flash-Lite found 96% of medicines and 90% of tests, 0 wrong items, ~19 s and
  ~$0.035 per 15 minutes; Gemini 3.8 Flash 100% / 100% but ~88 s, ~$0.075, and 3 other people's medicines listed.
  Approach B with local Whisper: 66% / 50% (Whisper errors in dialect, no speakers).
- No made-up items: every wrong item was said in the visit (other people's medicines, the doctor's examples).
- Gemini 2.5 and all Pro models: HTTP 404 on our key. Gemini 3.8 Flash ran out of free daily quota part-way.
- Default for now: approach A, Gemini 3.5 Flash-Lite. Next: prompt fix for other people's medicines; keep the failed
  quote of removed items; paid run of OpenAI / ElevenLabs speech-to-text with the owner's OK.

## Fixes after the first benchmark (11 December 2026)

**Prompt (`scribe/prompt.py`, field descriptions in `scribe/schemas.py`).**
- Leave out medicines of someone else, and names the doctor gives only as examples in a question.
- Keep stopped medicines. Vaccines, injections and supplements count as medicines.
- Medicine and test names always in Latin letters, with the same brand or generic name that was said.
- One test per item. Past tests and results are not ordered tests.
- Quotes must be words in a row from one place: no "..." and no joining of two places.
- A longer list of "leave out" rules made Gemini 3.5 Flash-Lite drop real medicines, so the rule was kept short.

**Quote check (`scribe/textmatch.py`).**
- Filler sounds (um, uh) are ignored.
- A quote may run over 3 transcript lines (Whisper splits speech into short lines).
- A quote cut with "..." counts only if every part is found close together.
- Arabic ال / وال, unit spellings (mg = milligrams = ملغ) and number words 1–10 are normalised.
- New safety rule: a fuzzy match also needs the quote's words of 4+ letters in that part of the transcript.
  - Small slips are allowed: one changed letter per 5.
  - Numbers and units must match exactly.
  - A long quote may miss one word, but never a word of the item's own name.
  - So "I took some Ibuprofen" no longer matches "I took some Nurofen", which the old check accepted.
- Removed items now keep the failed quote (`unverified_items[].evidence`) so a person can see why.

**Measured** on the same 18 Sully visits, both runs scored by the same judge (Gemini 3.5 Flash-Lite, told that a brand
and its generic are the same medicine). B English is on 3 of 6 visits: the free quota ran out.

| Set-up | Medicines found | Tests found | Removed by quote check | Names in Arabic letters |
|---|---|---|---|---|
| A, Arabic | 96% → 89% | 88% → 91% | 5 → 5 | 23 → 0 |
| A, English | 44% → 57% | – | 2 → 1 | 0 → 0 |
| B (Whisper), Arabic | 70% → 80% | 55% → 85% | 47 → 16 | 15 → 0 |

- Gemini 3.8 Flash on the four trap visits listed none of the trap items: friend's Xanax, sister's Vicks,
  misnamed aspirin, the doctor's example antihistamines. Before the fix it listed all of them.
- Replaying the new check on 563 quotes that passed before rejects 0 of them.
- A's lower medicine figure comes mostly from one antenatal visit whose output changes from run to run.
- Remaining work:
  - repeat the runs a few times to average the noise;
  - use a stronger judge (paid, with the owner's OK).
