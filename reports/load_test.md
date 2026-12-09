# Start-up and load test (2026-12-09)

**Setup.** Docker is not installed on this machine, so the container was reproduced as closely as possible
without it: a clean Python 3.11 environment built only from `services/ingestion/requirements.txt` (as the
Dockerfile does), the same files the image copies (`medrec/`, `config/`, `services/ingestion/app/`), started with
the Dockerfile's exact command (`uvicorn app.main:app --workers 2 --no-access-log`), with an empty environment
and no API keys, so the offline stand-in model answered. **This measures the service's own work** (file checks,
PDF rendering, image preparation, routing, validation), **not the AI model's time.**
Tool: `tools/load_test.py` (237 made-up files of every arrival route; held documents are never used).

| Uploads at once | Files | Throughput | Median | 95th percentile | Slowest | Server errors |
|---|---|---|---|---|---|---|
| 1 | 40 | 503 / min | 0.06 s | 0.46 s | 0.68 s | 0 |
| 4 | 80 | 1,130 / min | 0.08 s | 0.71 s | 1.46 s | 0 |
| 8 | 160 | 1,680 / min | 0.23 s | 0.81 s | 1.41 s | 0 |
| 16 | 237 | 1,648 / min | 0.56 s | 1.47 s | 2.45 s | 0 |

- Every non-200 answer was a correct refusal of a must-refuse file (413/415/422/400); no 500s, no time-outs,
  no crash in the log.
- **Memory:** each worker grows to about 600–700 MB under load (300-DPI page rendering). Give the container
  **≥ 1.5 GB RAM for 2 workers**.
- The service saturates at about 8 uploads at once with 2 workers (~1,650 files/min of its own work).
- Checked on the running server: 3 photos sent as `files` came back as one 3-page report; an AVIF photo was
  read; a damaged AVIF was refused with 422.

**What this does not show.** Real throughput is set by the AI model: 5–13 s per page in the earlier runs and the
provider's rate limits, so documents per minute with a real model is not known yet; the paid run records the
time per page for every document, and a short real-model load test (a few dollars) should follow it. The Docker image itself still has to be built once on a machine with Docker:
`cd services/ingestion && cp .env.example .env && docker compose up --build`.
