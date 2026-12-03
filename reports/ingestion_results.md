# Ingestion evaluation — 2026-12-03 00:18 UTC

**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers test the pipeline and the scorer, they are NOT model results.**

Run directory: `data/runs/ingestion/20261203-001837-mock-truth` · documents: 213 · headline: **silent-error rate** = share of scored documents with a wrong or invented value that was NOT flagged for review.

## By dataset

| dataset | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clinocr | 20 | 20 | **0.0%** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/20/0 | 35 / 43 | 0.0000 | 0.000 |
| clinocr_templates | 14 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 14/0/0 | 2 / 4 | 0.0000 | — |
| crelio_ar_sample | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/24/0 | 34 / 34 | 0.0000 | — |
| egypt_labs | 20 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/20/0 | 37 / 42 | 0.0000 | — |
| sa_moh_lung_protocol_neg | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 0/12/0 | 51 / 51 | 0.0000 | — |
| synthetic | 17 | 17 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 4/15/1 | 37 / 231 | 0.0000 | — |
| synthetic_f0 | 140 | 136 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 51/148/0 | 39 / 228 | 0.0000 | — |

## By source_format

| source_format | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| docx | 25 | 11 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 25/0/0 | 3 / 8 | 0.0000 | — |
| heic | 41 | 41 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/41/0 | 91 / 136 | 0.0000 | — |
| image | 40 | 20 | **0.0%** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/40/0 | 36 / 43 | 0.0000 | 0.000 |
| native_pdf | 52 | 47 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 44/92/1 | 24 / 115 | 0.0000 | — |
| other | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | — | — | 0/0/0 | 0 / 0 | — | — |
| photo | 27 | 27 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/27/0 | 36 / 43 | 0.0000 | — |
| scanned_pdf | 27 | 27 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/39/0 | 226 / 235 | 0.0000 | — |

## By language

| language | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | 36 | 35 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 2/72/0 | 38 / 224 | 0.0000 | — |
| en | 84 | 65 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 63/64/1 | 33 / 227 | 0.0000 | 0.000 |
| mixed | 93 | 73 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 4/103/0 | 37 / 230 | 0.0000 | — |

## By handwritten

| handwritten | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n | 184 | 144 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 69/210/1 | 36 / 227 | 0.0000 | 0.000 |
| y | 29 | 29 | **0.0%** | 0.0 | — | — | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/29/0 | 41 / 234 | 0.0000 | 0.000 |

## Expected behaviour (negatives, mixed/broken routing)

12/12 as expected: 

