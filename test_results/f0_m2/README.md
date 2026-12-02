# F0_M2 results

Dataset seed: `42` · generator v1.0 · regenerate with `uv run python -m tools.capture_results --milestone f0_m2`

**Tests:** `============================= 246 passed in 1.09s ==============================` (full log: [pytest.txt](pytest.txt))

| File | What it shows |
|---|---|
| `swagger_docs.png` | Swagger UI (`/docs`) served by the service with no API keys: upload endpoint, X-Internal-API-Key auth, success schema and the error shape for every status code. |
| `health.json` | `/health` with no keys: provider fell back to `mock` (D38). |
| `sample_upload_mock.json` | Upload of synthetic `20_multipage_en.pdf` (mock provider, no fixture): per-page routes, fail-closed review reasons, mock warning. |
| `sample_error_401.json` | Missing `X-Internal-API-Key` -> 401 in the structured error shape. |
