# Ingestion evaluation — 2026-12-03 17:13 UTC

**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers test the pipeline and the scorer, they are NOT model results.**

Run directory: `data/runs/ingestion/20261203-171337-mock-truth-v1.1` · documents: 157 · headline: **silent-error rate** = share of scored documents with a wrong or invented value that was NOT flagged for review.

## By dataset

| dataset | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| synthetic | 17 | 17 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 4/15/1 | 36 / 227 | 0.0000 | — |
| synthetic_f0 | 140 | 136 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 51/148/0 | 38 / 224 | 0.0000 | — |

## By source_format

| source_format | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| docx | 11 | 11 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 11/0/0 | 6 / 7 | 0.0000 | — |
| heic | 41 | 41 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/41/0 | 89 / 132 | 0.0000 | — |
| native_pdf | 50 | 47 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 44/56/1 | 22 / 113 | 0.0000 | — |
| other | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | — | — | 0/0/0 | 0 / 0 | — | — |
| photo | 27 | 27 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/27/0 | 36 / 42 | 0.0000 | — |
| scanned_pdf | 27 | 27 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/39/0 | 223 / 231 | 0.0000 | — |

## By language

| language | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | 35 | 35 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 2/48/0 | 38 / 221 | 0.0000 | — |
| en | 49 | 45 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 49/32/1 | 36 / 227 | 0.0000 | — |
| mixed | 73 | 73 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 4/83/0 | 43 / 227 | 0.0000 | — |

## By handwritten

| handwritten | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n | 133 | 129 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 55/139/1 | 37 / 226 | 0.0000 | — |
| y | 24 | 24 | **0.0%** | 0.0 | — | — | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/24/0 | 73 / 231 | 0.0000 | — |

## Expected behaviour (negatives, mixed/broken routing)

12/12 as expected: 

