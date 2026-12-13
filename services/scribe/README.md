# Visit scribe (Feature 1): audio of a doctor visit → JSON

Records of what the doctor said: complaint, the doctor's assessment, medicines (with dose, how often, how long,
status: new / continue / changed / stopped / mentioned), tests ordered, instructions, plus a plain-language
summary and word explanations **written by AI and kept apart** from the facts. Arabic dialects, English, and both
mixed. Design and the review of the original spec: [docs/DESIGN_scribe.md](../../docs/DESIGN_scribe.md).

## Rules

- **Consent:** every call needs `consent_confirmed=true` (everyone recorded agreed), else 422 `consent_required`.
- **Copy, never invent:** unspoken values are null. Each fact carries a short quote; the code checks the quote is in
  the transcript and **removes** items whose quote is not there (`unverified_items`, flag
  `unsupported_items_removed`).
- **Who said it:** speaker-separating speech-to-text; a "new" medicine found in the patient's words is flagged.
- **Privacy:** audio in memory only, never stored or logged; phone, ID / Iqama numbers and e-mails are masked before
  the text model sees the transcript, and in the answer. Paid APIs that do not train on data only. Gemini audio is
  sent inline, never through the File API (which keeps files 48 hours).

## Endpoints

| Endpoint | Use |
|---|---|
| `POST /api/v1/ai/ingest-consultation-upload` | multipart `file` + form `consent_confirmed`, `consultation_id`, `language_hint` (ar/en/auto), `summary_language` (ar/en/auto), `include_transcript` |
| `POST /api/v1/ai/ingest-consultation` | JSON `{audio_url, consent_confirmed, ...}`; https host on `SCRIBE_ALLOWED_URL_HOSTS`, Layer 0's SSRF rules |
| `GET /health` | liveness and configured providers |

Header `X-Internal-API-Key` on `/api/v1/ai/*`. Formats (checked by bytes): M4A/AAC, MP3, WAV, OGG/Opus, WebM, FLAC,
AMR. Limits: 100 MB, 90 minutes. Errors: `{status, error_code, message, request_id}`.

## Approaches and providers (`.env.example` lists every setting)

| `SCRIBE_APPROACH` | Steps | Providers |
|---|---|---|
| `B` (default) | speech-to-text → text model | STT: `openai` (`gpt-4o-transcribe-diarize`, speakers), `elevenlabs` (`scribe_v2`, speakers), `openai_compatible` (e.g. Groq Whisper, no speakers → flagged). Text: `openai_compatible` (OpenAI, OpenRouter, DeepSeek, Gemini's OpenAI endpoint), `anthropic` |
| `A` | one audio-model call (transcript + JSON) | `gemini` |

Everything defaults to `mock` (stand-in answers, marked `processing.mock=true` and flag `mock_provider`).

## Run and test

```bash
make scribe          # port 8003, Swagger UI at /docs
make scribe-test     # unit tests, no network
make scribe-audio    # macOS: 5 made-up test visits -> testset/audio (git-ignored)
make scribe-eval     # free wiring check: must show 0 invented and 100 %
```

Benchmark with real providers (S11/S12): `tools/eval_scribe.py` prints the estimated cost and stops; it runs only
with `--yes`, after the owner's OK. Hard gate: invented medicines or tests = 0. The Mac voices are for wiring checks;
the model choice needs real role-played recordings by the team (Gulf, Egyptian, English, code-switching).

Team test page: the Layer 0 `/demo` page has a **Record a visit** tab (record in the browser or upload a file).

**Patient consent (PDPL):** with any real provider set, the request must carry `X-Patient-Consent` with `ai` (and `abroad` unless `SCRIBE_AI_PROVIDER_ABROAD=false`), else `403 ai_consent_required` before the audio is read or fetched. This is separate from `consent_confirmed` (everyone agreed to the recording).
