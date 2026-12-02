# F0_M3 results

Dataset seed: `42` · generator v1.0 · regenerate with `uv run python -m tools.capture_results --milestone f0_m3`

**Tests:** `============================= 317 passed in 1.93s ==============================` (full log: [pytest.txt](pytest.txt))

| File | What it shows |
|---|---|
| `router_fixtures.png` | Per-page route + reason + signals for 9 fixture PDFs (clean EN/AR, reversed, fragmented, presentation-form, Arabic-Indic digits, scan, OCR layer, blank). |
| `heic_roundtrip.png` | iPhone-style HEIC (irot + EXIF 1/3/6/8): stored pixels vs. prepared image, upright once. |
| `text_layer_synthetic.csv` | `check_text_layer.py --pages` on the 25 part-1 synthetic docs (per document and per page). The Chromium-made Arabic PDFs are `suspect_broken`. |
