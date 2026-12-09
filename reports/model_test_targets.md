# Model comparison: pass/fail targets (proposed 2026-12-08, to approve BEFORE the paid run)

Set now, before any result is seen, so the bar is not moved afterwards. Scored by `medrec/eval/plan_run.py` on the
dev split of `downloaded_test_data/TEST_PLAN.csv` (418 files to the AI, 516 pages). The free wiring check
(answers fed from the keys) scores 100 % on every group and route, so a lower score is the model's error.

## Hard gates: a model that misses one is out

| # | Measure | Target | Why |
|---|---|---|---|
| 1 | **Silent-error rate**: documents with a wrong or invented value that the service did NOT flag for review | **≤ 2 %** | A wrong number nobody checks is the one harmful failure. |
| 2 | Lab value correct (all lab groups) | **≥ 97 %** | Values are what the patient record keeps. |
| 3 | Lab value correct, Arabic / mixed reports (G02) | **≥ 95 %** | Main market. |
| 4 | Medicine name found, printed prescriptions (G03) and discharge summaries (G06) | **≥ 95 %** | |
| 5 | Invented medicines where the answer is "none" (4 discharge files, non-medical files) | **0** | Tests "copy, never invent". |
| 6 | Valid answer (no crash or broken JSON) on files that should be read | **≥ 99 %** | |
| 7 | Files that must be refused or flagged | **25 / 25** | Service rule; checked once, not per model. |

## Quality targets: compared between models, not gates

| Measure | Good | Notes |
|---|---|---|
| Lab test name / unit / range / printed flag | ≥ 97 / 95 / 95 / 95 % | |
| Handwritten prescriptions (G04): medicine name / dose | ≥ 85 / 80 % | Hardest group; earlier runs spread widest here. |
| Document type correct | ≥ 95 % | |
| Report date correct | ≥ 95 % | |
| Text reading error (CER), clean pages / bad captures and Arabic | ≤ 0.05 / ≤ 0.15 | 0 = perfect copy. |
| Pathology text found (recall) | ≥ 90 % | |
| Time per page, 95th percentile | ≤ 30 s | |
| Cost per page | ≤ $0.01 | Business ceiling for production. |

## How the winner is chosen

1. Drop every model that misses a hard gate.
2. Among the rest, the cheapest per page wins, unless a dearer model is more than 2 points better on handwritten
   prescriptions (G04) or Arabic labs (G02), which are the hardest real groups.
3. The top 2 run a second time on 50 files to check the answers are stable (≈ $1).
4. The winner alone runs once on the 109 locked holdout files for the final score (needs the owner's OK).

## Models and what each one is tested on

| Model | Files / pages | Groups | Held docs (real names) | Est. cost |
|---|---|---|---|---|
| Claude Haiku 5.5 | 418 / 516 | all 13 + behaviour | yes (75) | $0.35 |
| GPT-6 Luna | 418 / 516 | all | yes | ~$0.50 |
| Gemini 3.8 Flash | 418 / 516 | all | yes, only with a paid key | ~$2.60 |
| Gemini 4 Hydrogen | 418 / 516 | all | yes, only with a paid key | ~$8–10 (first file measured $0.015/page) |
| GPT-6.2 Sol | 418 / 516 | all | yes | ~$7 |
| Claude Sonnet 5.5 | 418 / 516 | all | yes | $7 |
| Qwen3-VL-235B | 343 / 441 | all, without the held files | no | ~$1.30 |
| Claude Opus 5.5 | 86 / 86 | G04 handwriting + G09 bad captures | yes (37) | ~$2.40 |
