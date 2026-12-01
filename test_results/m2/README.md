# M2 results

Dataset seed: `42` · generator v1.0 · regenerate with `uv run python -m tools.capture_results --milestone m2`

**Tests:** `============================= 169 passed in 0.78s ==============================` (full log: [pytest.txt](pytest.txt))

| File | What it shows |
|---|---|
| `preview.png` | Contact sheet: page 1 of all 25 synthetic documents. |
| `documents/` | Every page of every document; green box = truth location of each lab value (label = truth `tid` in `<doc>.truth.json`). |
| `checks/arabic_render_06_header_table.png` | Arabic shaping + RTL check (doc 06): joined letters, RTL labels, Arabic-Indic digits, `٫`, and Arabic-digit ranges that read right-to-left (trap `arabic_digit_range_rtl`). |
| `checks/trap_13_5_scanned_10.png` | Trap `ocr_13_5`: hemoglobin 13.5 on the harshest scan (doc 10). |
| `checks/poor_photo_18.png, poor_photo_19.png` | The two deliberately poor photos, cropped: blurred and low-contrast but still human-readable. |
| `checks/trap_less_than_0_5_doc03.png` | Trap `less_than_0_5`: CRP printed as `<0.5` (doc 03). |
| `documents/20_multipage_en_p3.jpg` | Trap `blank_page`: the blank last page. |
