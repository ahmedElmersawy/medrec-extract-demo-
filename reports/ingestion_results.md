# Ingestion evaluation — 2026-12-03 17:41 UTC

**MOCK-TRUTH WIRING CHECK — the provider answered from the truth files. These numbers test the pipeline and the scorer, they are NOT model results.**

Run directory: `data/runs/20261203-174134-mock-truth-v1` · documents: 120 · headline: **silent-error rate** = share of scored documents with a wrong or invented value that was NOT flagged for review.

## By dataset

| dataset | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clinocr | 20 | 20 | **0.0%** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/20/0 | 37 / 48 | 0.0000 | 0.000 |
| clinocr_templates | 6 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 6/0/0 | 3 / 5 | 0.0000 | — |
| crelio_ar_sample | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/24/0 | 34 / 34 | 0.0000 | — |
| egypt_labs | 15 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/15/0 | 35 / 39 | 0.0000 | — |
| sa_moh_lung_protocol_neg | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 0/12/0 | 50 / 50 | 0.0000 | — |
| synthetic | 17 | 17 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 4/15/1 | 38 / 226 | 0.0000 | — |
| synthetic_f0 | 60 | 56 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 28/55/0 | 36 / 229 | 0.0000 | — |

## By source_format

| source_format | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| docx | 11 | 5 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 11/0/0 | 3 / 6 | 0.0000 | — |
| heic | 13 | 13 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/13/0 | 86 / 101 | 0.0000 | — |
| image | 35 | 20 | **0.0%** | — | — | — | — | — | — | — | — | — | — | — | 100.0% | 100.0% | 0/35/0 | 35 / 44 | 0.0000 | 0.000 |
| native_pdf | 32 | 27 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 27/63/1 | 23 / 113 | 0.0000 | — |
| other | 1 | 0 | **—** | — | — | — | — | — | — | — | — | — | — | — | — | — | 0/0/0 | 0 / 0 | — | — |
| photo | 14 | 14 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/14/0 | 35 / 39 | 0.0000 | — |
| scanned_pdf | 14 | 14 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/16/0 | 225 / 230 | 0.0000 | — |

## By language

| language | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ar | 17 | 16 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 0/43/0 | 36 / 91 | 0.0000 | — |
| en | 58 | 47 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 37/52/1 | 34 / 223 | 0.0000 | 0.000 |
| mixed | 45 | 30 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 1/46/0 | 35 / 229 | 0.0000 | — |

## By handwritten

| handwritten | docs | scored | **silent-error rate** | silent wrong values / 100 | test name | value | unit | range | flag | med name | dosage | frequency | doc type | report date | valid JSON | review rate | routes (text/vision/skip) | p50 / p95 ms per page | USD per page | raw-text CER |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n | 109 | 82 | **0.0%** | 0.0 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 38/130/1 | 35 / 224 | 0.0000 | 0.000 |
| y | 11 | 11 | **0.0%** | 0.0 | — | — | — | — | — | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 0/11/0 | 39 / 229 | 0.0000 | 0.000 |

## Expected behaviour (negatives, mixed/broken routing)

12/12 as expected: 

