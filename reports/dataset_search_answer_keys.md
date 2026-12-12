# Layer 0 accuracy proof: datasets with answer keys (search of 2026-12-07)

Goal: for each of the 13 document groups, find real documents that come **with a correct extraction** (an answer key).
Where data exists but has no answer key, it is listed as "data found, no answer key".

## Re-checked group sizes

25 documents per group gives a per-document rate with about ±18 points of uncertainty. That is too wide for the
groups where one wrong answer is costly. Field-level numbers are fine at 25 (a lab report has about 15–25 values).
The sizes below move documents to where the risk is.

| # | Group | Before | Now | Why |
|---|---|---|---|---|
| 1 | Lab, English | 25 | 25 | many values per document |
| 2 | Lab, Arabic / mixed | 25 | **40** | main market |
| 3 | Prescription, printed | 25 | 25 | |
| 4 | Prescription, handwritten | 25 | **40** | hardest and highest risk |
| 5 | Radiology | 25 | **20** | only text, type and date to check |
| 6 | Discharge / notes | 25 | **20** | same |
| 7 | Vaccination / sick leave / forms | 25 | **20** | few fields |
| 8 | Multi-page (5+) | 25 | **15** | each holds many values |
| 9 | Bad captures | 25 | 25 | |
| 10 | Not medical / junk | 25 | 25 | cheap; answer is just "reject" |
| 11 | Specialty tests (pathology, ECG, eye, dental) | 10 | 10 | |
| 12 | Medicine box photos | 10 | 10 | |
| 13 | Financial / admin | 10 | 10 | |
| | **Total** | 280 | **285** | + 100 holdout |

Plus about 25 behaviour-test files for the arrival routes (password PDF, DICOM, Excel/ZIP, screenshot, WhatsApp
photo, several photos of one report). These need no answer key, only "fails safely".

## What was found, group by group

| # | Need | Best source found | Real? | Answer key? | Licence | Status |
|---|---|---|---|---|---|---|
| 1 | 25 | ClinOCR-Bench lab tables (have) · MedRepBench 1,925 lab images (Chinese) | yes | ClinOCR: full text only. MedRepBench: **name/value/unit/range per item**, but in Chinese | MIT · CC BY-NC 4.0 | **Data found, no answer key** for English. MedRepBench has keys but is Chinese and non-commercial |
| 2 | 40 | Egypt labs, Mendeley bygfmk4rx9 v2 (have, 260) | yes | **none** (our 40 key files are empty "todo") | CC BY 4.0 | **Data found, no answer key.** Google labelled 14 of them for MedGemma 1.5, not released |
| 3 | 25 | Kaggle *Bilingual medical prescriptions AR/EN* (571) · Kaggle synthetic Rx (Apache-2.0, labels.csv) · our 36 synthetic | yes / synthetic | **yes: medication, dosage, frequency** | MIT · Apache-2.0 | **Found with answer key.** Needs a free Kaggle key to download |
| 4 | 40 | Same Kaggle AR/EN set (handwritten part) · BHCP-DOC Urdu-English 893 (line labels) · Doctors' Handwritten Rx BD (word crops only) | yes | **yes** (Kaggle set); BHCP-DOC line labels; BD words only | MIT · unclear · ODbL | **Found with answer key** (Kaggle set). Quality must be spot-checked |
| 5 | 20 | ClinOCR imaging reports (have) · Open-i / IU-Xray 3,955 real text reports | yes | **full text** (enough: radiology has no lab/medicine fields) | MIT · mirror says CC BY-NC-ND | **Found with answer key** (text). Type and date to add, minutes per document |
| 6 | 20 | ClinOCR notes (have) · MTSamples ~5,000 transcribed reports · SynthMedic 900 synthetic discharge summaries | real / synthetic | full text; **medicine list not labelled** | MIT · CC0 (per CRAN docs) · open (Zenodo; licence field empty) | **Partly**: text key yes, medicine fields need labelling (fast, text is given) |
| 7 | 20 | Bahrain vaccination certificate specimen (have) · our 30 synthetic | specimen / synthetic | synthetic only | eval-only | **Not found** (real). Collect Sehhaty sick-leave / vaccination exports from the team |
| 8 | 15 | Crelio Arabic 19-page sample (have) · TCGA pathology PDFs · generator | yes / synthetic | synthetic only | eval-only · CC BY 4.0 | **Synthetic only** with a key; 1 real draft |
| 9 | 25 | ClinOCR poor / rotated / mixed (have) · damage our labelled documents (blur, rotate, crumple, WhatsApp-compress) | yes | text (ClinOCR) · **full key carried over** when we damage a labelled document | MIT | **Covered** |
| 10 | 25 | Misraj-DocOCR (Arabic, not medical) · RVL-CDIP (16 office classes) | yes | key is just "reject / other" | Apache-2.0 · unclear | **Covered** (use Misraj) |
| 11 | 10 | TCGA-Reports 9,523 pathology reports (Mendeley hyg5xkznpx, text) + original PDFs on GDC · ECG-Image-Database 35,595 printed/photographed ECGs (PhysioNet 2024) · prostate pathology 579 (Zenodo 14175293, text + field key) | yes | pathology: **full text**; ECG: signal truth (we check "no invented numbers") | CC BY 4.0 · PhysioNet open · CC BY 4.0 | **Found with answer key** (pathology, ECG). Eye and dental: **not found** |
| 12 | 10 | Roboflow medicine packaging 865 · HF Medicine_boxes_annotated | yes | boxes only, **no text** | public domain · unclear | **Data found, no answer key.** Easier: the team photographs 10 boxes at home; the key is printed on the box |
| 13 | 10 | none medical. MIDD general invoices (630, CC BY 4.0) | — | — | — | **Not found.** Collect or generate |

Screenshots, password PDFs, DICOM and multi-photo reports: **no public sets**. We make them ourselves (minutes each).

## Bottom line

- **Real documents with a usable answer key exist for 5 groups**: printed and handwritten prescriptions (Kaggle AR/EN set),
  radiology, specialty tests (pathology, ECG), bad captures, and not-medical documents.
- **Data found, no answer key for 4 groups**: English labs, **Arabic labs**, medicine boxes, discharge medicine lists.
  Fill with the pre-filled labelling sheet (4-model consensus, a person checks).
- **Not found at all for 3 groups**: real forms / sick leave / vaccination, financial / admin, multi-page (real).
  Fill with team collection and the synthetic generator.
- **No public real lab report anywhere has a field-level key in English or Arabic.** Labs are the most common upload,
  so labelling labs is the one job that cannot be skipped.

## Sources

- MedRepBench: https://huggingface.co/datasets/MedRepBench/MedRepBench (card read 2026-12-07)
- MedGemma 1.5 technical report (Mendeley labs, 14 images): https://arxiv.org/pdf/2604.05081
- Kaggle bilingual prescriptions: https://www.kaggle.com/datasets/nooralzoghby/bilingual-medical-prescriptions-arabic-and-english (API read 2026-12-07: MIT, v1, 571 images, Medication/Dosage/Frequency)
- Kaggle synthetic prescriptions: https://www.kaggle.com/datasets/priyanshuyav13/synthetic-medical-prescription-ocr-dataset
- Doctors' Handwritten Prescription BD: https://www.kaggle.com/datasets/mamun1113/doctors-handwritten-prescription-bd-dataset
- BHCP-DOC: https://icpr2026orgteam.github.io/WSpapers/pdfs/paper_0031.pdf
- Open-i / IU-Xray: https://pmc.ncbi.nlm.nih.gov/articles/PMC5009925 · https://huggingface.co/datasets/ykumards/open-i
- MTSamples licence: https://search.r-project.org/CRAN/refmans/clinspacy/html/dataset_mtsamples.html
- SynthMedic: https://zenodo.org/records/17127130
- TCGA-Reports: https://data.mendeley.com/datasets/hyg5xkznpx/1 (CC BY 4.0 via Mendeley API)
- Prostate pathology 579: https://zenodo.org/records/14175293 (CC BY 4.0; files PRAD_reports_eng.xlsx, PRAD_ground_truth.xlsx)
- ECG-Image-Database / Kit: https://pubmed.ncbi.nlm.nih.gov/39150768/
- Roboflow medicine packaging: https://universe.roboflow.com/fyp-hdzz0/medicine-packaging/dataset/8
- MIDD invoices: https://www.mdpi.com/2306-5729/6/7/78
- RVL-CDIP: https://huggingface.co/datasets/aharley/rvl_cdip
- Misraj-DocOCR: https://huggingface.co/datasets/Misraj/Misraj-DocOCR
