# The services

Every service has the same layout, so once you know one you know all seven:

```
services/<name>/
  README.md          what it does, endpoints, settings, limits
  Dockerfile         build from the repo root: docker build -f services/<name>/Dockerfile -t medrec-<name> .
  requirements.in    direct dependencies;  requirements.txt  the pinned versions the image installs
  .env.example       every setting (copy to .env, git-ignored; secrets from the environment only)
  <package>/         main.py (app, routes, errors)  config.py (settings)  schemas.py (request / response)
                     logs.py (ids, counts, timings only)  errors.py (error codes)  + the service's own modules
  tests/             pytest, no keys, no network
  tools/             evaluation and sample scripts (where needed)
```

| Service | Port | Package | Own modules |
|---|---|---|---|
| [ingestion](ingestion/README.md) | 8000 | `app` | `pipeline.py`, `router.py` (per-page route), `services/` (readers, models, FHIR, health links), `demo_app.py` + `static/demo.html` (team test page) |
| [translator](translator/README.md) | 8001 | `translator` | `facts.py`, `translate.py`, `safety.py`, `wording.py`, `llm/` |
| [record](record/README.md) | 8002 | `record` | `build.py` (merge, timeline), `ips.py` (FHIR patient summary) |
| [scribe](scribe/README.md) | 8003 | `scribe` | `pipeline.py`, `providers.py`, `audio.py`, `textmatch.py` (quote check), `pii.py` |
| [brief](brief/README.md) | 8004 | `brief` | `build.py` (content), `pdf.py` (Arabic / English PDF), `suggest.py` (questions), `letter.py` |
| [connect](connect/README.md) | 8006 | `connect` | `smart.py` (sign-in, tokens, signed assertion), `fetch.py` (read and split the record), `directory.py` (hospital search), `http.py` (safe calls) |
| [assistant](assistant/README.md) | 8005 | `assistant` | `chat.py`, `intents.py` + `answers.py` (code answers), `rag.py`, `summary.py`, `safety.py`, `wording.py` |

Shared code lives in `../medrec/` (consent, identifier masking, text checks, launch checks, parsing, catalog).
Every service: `GET /health` without a key; `/api/v1/ai/*` with `X-Internal-API-Key`; errors
`{status, error_code, message, request_id}`; stores nothing; `APP_ENV=production` fails closed (D141).
