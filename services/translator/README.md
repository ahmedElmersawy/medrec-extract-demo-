# Layer 1: Plain-Language Report Translator

> **Scheme change (2026-12-09):** the product pyramid is now 0 Ingestion, 1 Speech-to-Text (AI scribe),
> 2 Text LLM (RAG): AI Health Assistant & Plain-Language Summaries, 3 AI Doctor Visit Brief. This translator is
> the first piece of **layer 2** (plain-language summaries). It is parked on this branch until layer 2 starts.

Takes the JSON that Layer 0 (`services/ingestion`, profile v1.1) returns for a report and explains it to
the patient in plain Arabic or English. Not for clinical use.

## What it does

| Part of the answer | Written by | Notes |
|---|---|---|
| `labs[].source`, `medications[].source` | copied from Layer 0 | values, ranges, doses: never changed |
| `labs[].position` (below / within / above / not compared) | **code** | printed value against the range printed on the same report |
| `labs[].position_text`, `overview.text`, `disclaimer` | **code** | fixed sentences in `translator/wording.py` |
| `labs[].about_test`, `labs[].general_context`, `medications[].about_medicine` | **AI**, then checked | general text about the test or medicine *name* |

The model never sees values, ranges, doses, dates, organisations or the raw text: only test names, units,
the code-computed position, and medicine names. Each AI sentence must pass `translator/safety.py` (no numbers,
no diagnosis or treatment words, right language and letters, short). A sentence that fails is removed, never
repaired, and the item shows `explanation_source: "none"`. If the model fails, the answer still has every fact
and code-written sentence, plus the warning `ai_explanations_unavailable`.

A result is **not compared** when there is no printed range, the range depends on sex or age
(`M: 13-17 F: 12-15`, `Adult: …`), the value or range cannot be read safely, the value is physically
implausible for the test (likely a reading error), or the value is a limit like `<5` that overlaps the range.

## Endpoint

`POST /api/v1/ai/translate-report` with header `X-Internal-API-Key`.

```json
{"report": { ...Layer 0 response... }, "language": "ar", "document_id": "optional"}
```

Answer (shortened):

```json
{
  "status": "success", "request_id": "…", "language": "ar",
  "content_label": "ai_interpretation",
  "disclaimer": "كُتب هذا الشرح بمساعدة الذكاء الاصطناعي …",
  "based_on_unreviewed_extraction": false,
  "overview": {"labs_total": 3, "above_range": 1, "below_range": 0, "within_range": 1, "not_compared": 1,
               "printed_flag_disagreements": 0, "text": "…"},
  "labs": [{"item_id": "lab-0", "source": {"test_name": "Hemoglobin", "value": "17.2", "…": "…"},
            "position": "above_range", "not_compared_reason": null, "printed_flag_disagrees": false,
            "position_text": "نتيجتك أعلى من المعدل المرجعي المطبوع في تقريرك.",
            "about_test": "…", "general_context": "…", "explanation_source": "ai", "needs_review": false}],
  "medications": [{"item_id": "med-0", "source": {"name": "Amoxicillin", "…": "…"},
                   "about_medicine": "…", "explanation_source": "ai"}],
  "model": {"provider": "anthropic", "model": "claude-haiku-5-5"},
  "warnings": []
}
```

`item_id` is `lab-<i>` / `med-<i>`, the item's index in the Layer 0 lists, so the app can link each
explanation to its row and page.

Errors: `{"status": "error", "error_code", "message", "request_id"}`. Codes: `unauthorized` 401,
`request_too_large` 413 (body over 512 KB), `too_many_items` 413 (over 200 labs / 60 medicines),
`validation_error` 422, `internal_error` 500. Model failures are **not** errors (see above).

## Run

```bash
cp services/translator/.env.example services/translator/.env   # set INTERNAL_API_KEY, provider and key
cd services/translator && PYTHONPATH=.:../.. uv run uvicorn translator.main:app --port 8001
# tests (mock model, no network):
uv run pytest services/translator/tests
# Docker, from the repo root:
docker build -f services/translator/Dockerfile -t medrec-translator .
```

Providers: `mock` (default), `anthropic` (default model `claude-haiku-5-5`), `openrouter` (requests only hosts
that do not keep prompts: `data_collection: deny`), `gemini` (paid key only). A missing key falls back to the
mock and `/health` shows `provider_fallback_to_mock: true`.

Same rules as Layer 0: logs carry ids, counts and timings only (allowlist in `translator/logs.py`),
nothing is written to disk, secrets come from the environment.

## Limits of this version

- Lab results and medicines only. Free-text reports (radiology, discharge text) are not explained yet.
- AI text quality is not measured yet. A first run with a cheap model wrote Arabic with spelling mistakes;
  the safety checks cannot catch spelling. Choosing the model needs a small review by an Arabic reader
  (see `docs/DESIGN_layer1.md`).
- No caching: the same test name is explained again on every report.

**Patient consent (PDPL):** AI explanations need `X-Patient-Consent` with `ai` (and `abroad` unless `AI_PROVIDER_ABROAD=false`). Without it the answer still has every fact and code-written sentence, with the warning `ai_explanations_unavailable: no_patient_consent`.
