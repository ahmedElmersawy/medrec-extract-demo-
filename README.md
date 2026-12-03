# Medical Records.ai — extraction demo, evaluation harness and ingestion service

> **Demo with synthetic data. Not for clinical use.** No HIPAA or PDPL compliance is claimed.

This repository holds two pieces of work:

| Part | What | Status |
|---|---|---|
| **Part 1** | Comparison harness for four lab-extraction approaches (native text, vision, OCR, adaptive hybrid) | Milestones 1–2 done (schema, validator, 25-document synthetic set); approaches and eval to follow |
| **Feature 0** | [AI Document Ingestion Microservice](services/ingestion/README.md): FastAPI, any medical file → flat JSON | Milestones 1–6 done; **waiting for API keys** for the real evaluation (M7) |

Start here:
- [`services/ingestion/README.md`](services/ingestion/README.md): run the service, the endpoints, env vars,
  limits, limitations.
- [`DECISIONS.md`](DECISIONS.md): every choice, with the reason (D1–D108).
- [`reports/`](reports/): dataset gap search, coverage matrix, patient-data check, text-layer results,
  labelling queue, evaluation reports.
- [`test_results/`](test_results/): visual evidence per milestone (`m2`, `f0_m2` … `f0_m6`).

```bash
make setup                         # or: uv sync --extra dataset --extra app --extra eval --extra service --extra datasets
make datasets                      # synthetic sets + downloads (skips what needs credentials) + manifest
make test                          # everything runs with no API keys
make eval-ingestion DRY_RUN=1      # routes + cost estimate, no API calls
make eval-ingestion YES=1          # real run (needs ANTHROPIC_API_KEY)
```

On macOS without the Xcode command-line tools, `make` is missing. Every target has a `uv run …` equivalent in
the `Makefile`.
