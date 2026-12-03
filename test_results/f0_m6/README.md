# F0_M6 results

Dataset seed: `42` · generator v1.0 · regenerate with `uv run python -m tools.capture_results --milestone f0_m6`

**Tests:** `============================= 381 passed in 5.49s ==============================` (full log: [pytest.txt](pytest.txt))

| File | What it shows |
|---|---|
| `dry_run.txt` | `make eval-ingestion DRY_RUN=1` with no keys: per-page routes summarised per dataset and the ESTIMATED cost of the default real run (held datasets excluded). No API calls. |
| `mock_truth_results.md` | Wiring check: the mock provider answered from the truth files, so every field should score 100 %. NOT model results. |
| `mock_truth_failures.md` | The failures report format (expected vs actual JSON + thumbnail path), from the wiring check. |
