# Feature 0: datasets and the extraction evaluation harness

*Moved from the root README on 18 December 2026; run these commands from the repo root.*

> **Demo with synthetic data. Not for clinical use.** No HIPAA or PDPL compliance is claimed.

**The product is Feature 0: the [AI Document Ingestion Microservice](../services/ingestion/README.md)**. It takes
any medical file (PDF, scan, phone photo, iPhone HEIC, Word; Arabic or English) and returns a small, flat JSON.

| Part | What | Status |
|---|---|---|
| **Feature 0** | Ingestion service + datasets + evaluation harness | Built and tested; real-model evaluation in progress |
| **Part 1** | Four-way comparison of extraction approaches (native text, vision, OCR, adaptive hybrid) | **Paused.** Its shared core (parsing, catalog, text-layer check, costs, eval, synthetic generator) is used by Feature 0. Feature 0's per-page router already does an adaptive route close to part-1 "A4", so the full four-way comparison is optional later work. Part-1-only code is in `docs/archive/part1_code/`. |

**Try your own files:** `make try`, then open http://localhost:8080. Each JSON is saved to `json_results/<same name as your file>.json`.

Start here:
- [`services/ingestion/README.md`](../services/ingestion/README.md): run the service, the endpoints, env vars,
  limits, limitations.
- [`DECISIONS.md`](../DECISIONS.md): every choice, with the reason.
- [`reports/`](../reports/): dataset gap search, coverage matrix, patient-data check, text-layer results,
  labelling queue, evaluation reports.
- [`test_results/`](../test_results/): visual evidence per milestone (`m2`, `f0_m2` … `f0_m6`).

```bash
make setup                         # or: uv sync --extra dataset --extra app --extra eval --extra service --extra datasets
make datasets                      # synthetic sets + downloads (skips what needs credentials) + manifest
make test                          # everything runs with no API keys
make eval-ingestion DRY_RUN=1      # routes + cost estimate, no API calls
make eval-ingestion YES=1          # real run (needs ANTHROPIC_API_KEY)
```

On macOS without the Xcode command-line tools, `make` is missing. Every target has a `uv run …` equivalent in
the `Makefile`.
