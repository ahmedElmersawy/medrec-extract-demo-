# Feature 0 — dataset gap search

Date: 2026-12-02. Scope: Part A (gaps 1–5) plus a page-level check of the three core datasets (gaps 6–7).

## How to read this report

- **Every item below comes from a page I opened** with the web search/fetch tools. Where a fact was not on the page, it says `unknown`.
- **Nothing was downloaded.** This workspace cannot reach GitHub, Hugging Face, Kaggle or Mendeley from the shell (proxy policy denies those hosts). So `downloaded` is `n` everywhere, and every `fits: yes` item has an entry in `scripts/datasets/fetch_external.py` for you to run inside the repo.
- **Text-layer checks for PDFs were not run** for the same reason. Where the fetch tool showed garbled text I note it as a **suspected** broken layer. Confirm with `scripts/datasets/check_text_layer.py`.
- **Pages I could not open:** the ClinOCR-Bench GitHub repo (not on the fetch allowlist), the full Kaggle page for `arabic_rx` (only metadata rendered), and `github.com/herrrickshaw/medscan`, a third-party table of medical OCR datasets (rate-limited twice). These are marked where relevant.
- Licence shorthand: `eval-only` = copyrighted sample or template, keep in `data/external/` (git-ignored), do not redistribute.

---

## Gap 1 — Saudi documents

| # | Name | Link | What it is | Count | Format | Language | Annotations | Licence | Fits | Downloaded |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | KSU sick-leave regulation with blank medical-report form (لائحة تقارير منح الإجازات المرضية) | https://sa.ksu.edu.sa/sites/sa.ksu.edu.sa/files/maradiah.docx | Saudi Civil Service regulation hosted by King Saud University. Contains Form 1 (request for medical exam) and Form 2 (sick-leave medical report: hospital, patient, MRN, visit/admission/discharge dates, recommendations, physician signature). Blank. | 1 doc, about 12 pages (estimated from page markers) | .docx | Arabic + English labels; **Hijri** date fields (`14هـ`) | none | unknown (no licence on page) → `eval-only` | partly (Saudi, but a blank form, not a lab report or prescription) | n |
| 2 | Al-Qassim handwritten prescriptions study (Mehdi & Saquib 2020) | https://doi.org/10.1177/2050312120977153 | Research assistants **scanned** about 600 handwritten prescriptions from Al-Qassim pharmacies (2016–17). 556 were eligible. No data-availability statement. | 556 scans (not public) | unknown | likely EN/AR (not stated) | paper scores missing items per prescription | article is CC BY-NC 4.0; **data not released** | yes if shared → **data request** | n |
| 3 | Qassim tertiary-hospital medication-error study (Al-Harkan et al.) | https://oamjms.eu/index.php/mjms/article/download/4330/4650 | Retrospective review of 213,489 prescriptions. Error reports only, no images described. | — | — | — | — | — | no (no images) | n |
| 4 | MOH Saudi publications (screening protocol, pharmacy-services leaflet) | moh.gov.sa (see Gap 3) | Official MOH PDFs. Not patient documents. | — | PDF | AR/EN | none | `eval-only` | no (not a report type we parse) | n |

**Searched and rejected:** Roboflow "saudi_dataset" (helmet/goggle detection), KAUH capsule endoscopy, KAU mammograms and the NAFLD ultrasound set (all medical images, not documents), NUPCO Wasfaty tender booklets (procurement documents), SASO lab lists (product-testing labs, not clinical).

**Lab chains:** I found no sample-report PDF published by Al Borg, Al Mokhtabar or other Saudi or Gulf lab chains. Searches returned company profiles only.

**Verdict: no public data. Needs your own collection and/or data requests.** The best lead is the Al-Qassim team. They hold scans of 556 real Saudi prescriptions and the corresponding author is reachable (see `reports/data_request_emails.md`).

---

## Gap 2 — Arabic-body reports and Hijri dates

### Documents

| # | Name | Link | What it is | Count | Format | Language | Annotations | Licence | Fits | Downloaded |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | CrelioHealth "Smart Report" — Arabic sample | https://creliohealth.com/assets/all-brochures/smart-reports/SmartReportArabic.pdf | LIS vendor demo lab report for a **dummy patient** (labelled "مريض وهمي"). Arabic body text with test names such as سكر الدم الصائم and فيتامين د. Units in Latin script. Western digits. Gregorian dates. | 1 doc, about 19 pages | PDF (native) | Arabic body | none; the values are printed, so truth can be hand-keyed | page says it is copyrighted and must not be reproduced → `eval-only` | **yes** (Arabic body). It also has two built-in inconsistencies: one result is flagged although within range, and one unit does not match its range unit. Both are good flag/unit tests. | n |
| 2 | KSU sick-leave form (see Gap 1 #1) | (above) | Blank form with **Hijri** date fields | 1 | .docx | AR/EN | none | `eval-only` | yes (Hijri) | n |
| 3 | Misraj-DocOCR | https://huggingface.co/datasets/Misraj/Misraj-DocOCR | Expert-verified Arabic document-to-Markdown OCR benchmark (real and synthetic pages). **Not medical.** | 400 pages | parquet (image + markdown) | Arabic | full text with structure (Markdown/HTML tables) | Apache-2.0 (from the dataset card YAML) | partly (Arabic OCR control set, not medical) | n |
| 4 | KITAB-Bench | https://mbzuai-oryx.github.io/KITAB-Bench/ | Arabic OCR and document-understanding benchmark, 9 domains and 36 sub-domains | 8,809 samples | mixed | Arabic | yes (per task) | unknown (not on the pages I opened) | partly (not medical) | n |

No public dataset of **real Arabic-body lab reports or Hijri-dated clinical documents** turned up.

### Arabic medical text corpora (for the synthetic generator)

| # | Name | Link | What it is | Size | Licence | Fits |
|---|---|---|---|---|---|---|
| 5 | SFDA registered drugs list | https://www.sfda.gov.sa/ar/node/89193 (2023 local list, xlsx, 166 KB) and https://sfda.gov.sa/en/node/17582 (drug list fields: scientific name, trade name, strength, dosage form, price) | Official Saudi drug names, strengths and dosage forms | unknown rows | unclear: the SFDA open-data page gives a generic open-data definition, but I saw no named licence | **yes** (best source of real Saudi drug names for synthetic prescriptions) |
| 6 | MOH Saudi immunization schedule | https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Immunization-Schedule.pdf | Bilingual vaccine names and schedule (for example BCG = السل, HepB = الكبدي ب) | 1 PDF | `eval-only` | yes (vaccine vocabulary) |
| 7 | TheArabicPile_Medical | https://huggingface.co/datasets/premio-ai/TheArabicPile_Medical | Arabic medical text corpus | 10K–100K rows | CC BY-NC 4.0 | partly (general medical prose, research only) |
| 8 | AHD: Arabic Healthcare Dataset | https://data.mendeley.com/datasets/mgj29ndgrk | Q&A text scraped from Altibbi | unknown | unknown (licence field not rendered) | partly |
| 9 | PEACH: parallel English–Arabic healthcare corpus | https://data.mendeley.com/datasets/5k6yrrhng7/2 | Sentence-aligned EN–AR patient leaflets | unknown | unknown | partly (good for bilingual instruction text) |
| 10 | Masader catalogue | https://github.com/ARBML/masader | Catalogue of 600+ Arabic NLP datasets. Load with `load_dataset('arbml/masader')` and filter for medical ones. | — | — | tool, not data |

**Verdict: partly covered.** There is one usable Arabic-body lab report (a vendor demo, eval-only) and one Hijri form. There is no annotated Arabic-body corpus. Fill the gap with the synthetic generator, using SFDA drug names, MOH vaccine names and Arabic-Indic digits and Hijri dates rendered by the generator.

---

## Gap 3 — native digital PDFs and Word files

| # | Name | Link | What it is | Format | Language | Text layer | Licence | Fits | Downloaded |
|---|---|---|---|---|---|---|---|---|---|
| 1 | KSU sick-leave form | (Gap 1 #1) | Blank medical report form | **.docx** | AR/EN | n/a (docx) | `eval-only` | **yes** | n |
| 2 | CrelioHealth Arabic sample report | (Gap 2 #1) | Lab report | PDF | AR | **suspected broken**: the fetch tool returned scrambled text for most of pages 2–17 | `eval-only` | **yes, and a candidate negative test** | n |
| 3 | Bahrain MOH COVID-19 vaccination certificate specimen | https://Www.moh.gov.bh/Content/Upload/File/637473881841190597-vaccination-certificates-6.pdf | Bilingual certificate layout with placeholder values (XXXX) | PDF | AR/EN | appears intact | `eval-only` | **yes** | n |
| 4 | MOH Saudi immunization schedule | (Gap 2 #6) | Bilingual table | PDF | AR/EN | appears intact | `eval-only` | yes | n |
| 5 | MOH Saudi Lung Cancer Screening Protocol 2026 | https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Lung-Cancer-Screening-Protocol.pdf | Protocol, not a patient report | PDF | EN (+AR logo) | **suspected bad OCR layer**: the extracted text contains Japanese characters and misspellings ("Hcalth") | `eval-only` | negative test only | n |
| 6 | Australian Commission sample discharge summary template | https://www.safetyandquality.gov.au/publications-and-resources/resource-library/sample-discharge-summary-template-draft-national-guidelines-screen-presentation-discharge-summaries | Government sample discharge summary | PDF (424 KB) | EN | not checked | unknown (licence not opened) | partly (English) | n |
| 7 | Template sites (template.net, carepatron, bizzlibrary) | e.g. https://www.template.net/editable/89337/undefined | Discharge summary and medical report templates in Word/Docs | .docx/PDF | EN | n/a | site terms not checked; "no attribution required" on template.net | partly | n |

**Bonus (broken Arabic text layers):** #2 and #5 are suspects. Arabic text from SASO's lab-list PDFs also came back in reversed visual order (the "page X of Y" footer was reversed). That pattern is a common broken-layer failure, but those PDFs are not medical. Run `check_text_layer.py` on all of them before tagging.

**Verdict: partly covered.** There is one Arabic .docx and a few native Arabic/bilingual PDFs, all eval-only. There are no native-PDF lab reports with Arabic body text except the vendor demo. Use the synthetic generator to export .docx and text-layer PDFs (it already controls the truth).

---

## Gap 4 — iPhone HEIC photos and multi-page documents

**HEIC:** I searched for HEIC document and HEIC receipt datasets. Nothing medical exists. The closest are receipt datasets (SROIE, ReceiptSense AR/EN receipts), which are JPEG, not HEIC. → **No public data.** `scripts/datasets/to_heic.py` converts a seeded sample of our photos and scans to HEIC with `pillow-heif`. It writes the EXIF Orientation tag (1/3/6/8) instead of rotating pixels, so rotation handling gets tested.

**Multi-page (3+ pages):**

| # | Name | Pages | Notes | Fits |
|---|---|---|---|---|
| 1 | CrelioHealth Arabic sample | about 19 | Lab panels continue across pages | yes (eval-only) |
| 2 | KSU sick-leave docx | about 12 (estimated from page markers) | Mostly regulation text; the forms are 2 pages | partly |
| 3 | Checkup2Action (arXiv 2605.11533) | 2–28, mean 12.96 | Chinese check-up reports with lab panels. The paper says statistics "will be released with the dataset", and I found no download. | no (not available) |
| 4 | Egypt labs (core) | unknown | The Mendeley page does not give page counts. Check locally. | check |

**Verdict: no public HEIC data, so the script covers it. Multi-page is partly covered** (one real multi-page Arabic report). Have the synthetic generator emit 3–5-page lab reports with tables split across pages.

---

## Gap 5 — other document types

| # | Name | Link | Type | Count | Language | Annotations | Licence | Fits |
|---|---|---|---|---|---|---|---|---|
| 1 | Bahrain MOH vaccination certificate specimen | (Gap 3 #3) | Vaccination certificate | 1 | AR/EN | none (fields are placeholders) | `eval-only` | **yes** |
| 2 | MOH Saudi "Vaccination Follow-up" guide | https://www.moh.gov.sa/eServices/cards/Documents/Vaccination-Follow-up.pdf | Step-by-step Sehhaty guide for downloading a vaccination report. Screenshots, no sample certificate visible in the text. | 1 | AR | none | `eval-only` | partly (shows the report flow, not the report) |
| 3 | IU-Xray / Open-I | https://pmc.ncbi.nlm.nih.gov/articles/PMC5009925 | 3,955 de-identified chest X-ray **text** reports | 3,955 | EN | MeSH/RadLex codes | not checked | partly (text only; render to PDF/image for testing) |
| 4 | MIMIC-CXR | https://physionet.org/content/mimic-cxr-jpg/2.0.0/ | 227,827 radiology text reports | large | EN | derived labels | PhysioNet credentialed access | no (credentialing and DUA; text only) |
| 5 | Arabic discharge form (Jotform) | https://www.jotform.com/ar/form-templates/preview/243011649654557/classic&nofs&disableSmartEmbed=1 | Arabic web form, "hospital discharge" | 1 | AR | none | site terms | partly (a web form, not a document) |
| 6 | MedDocBench | https://huggingface.co/datasets/Owenhku/meddocbench-full | Clinical forms with JSON truth | gated | **EN–Chinese** | JSON fields | non-commercial, gated | no (not Arabic; non-commercial) |

Searched in Arabic for تقرير أشعة نموذج, شهادة تطعيم نموذج and ملخص خروج المريض نموذج. The results were news items, Jotform forms, an Austrian Arabic CT leaflet and a Mosul University lecture PDF. None were radiology reports or discharge summaries.

**Verdict:** vaccination records are **partly covered** (one bilingual specimen). Radiology and discharge summaries have **no public Arabic data**. Use English text corpora (IU-Xray) rendered by the generator, plus your own collection.

---

## Gap 6 — answer keys (page-level check only)

The local files are not in this workspace, so this comes from the public pages only. Re-check against the files.

| Dataset | Licence (page) | What the page says about truth | Status |
|---|---|---|---|
| `egypt_labs`: Mendeley `bygfmk4rx9/2` | CC BY 4.0 | 260 reports from 24 Egyptian labs. English body, AR/EN headers. Three scan types: pdf-to-image, scanner-scanned, mobile-scanned. The page mentions a train/test split for an NER study but **names no label files**. | Field-level truth **missing**, so the labelling queue is needed |
| `arabic_rx`: Kaggle `nooralzoghby/…` | **unknown** (licence field not visible in what I could read) | 571 handwritten/printed bilingual prescriptions "with structured annotations". The dataset is still being expanded. | Annotations exist; field list unknown. Inspect locally and **pin the version**. |
| `clinocr`: ClinOCR-Bench | dataset licence **unknown**; the arXiv paper is CC BY-NC-SA 4.0 (that covers the paper, not the data) | 384 PHI-free scanned images in 6 subsets (Normal, Handwriting, Poor Quality, Rotation, Tables, Mix-artifacts) | Ground-truth format not stated on arXiv; the GitHub repo was not readable here |

### Field mapping (filled 2026-12-02 from `scripts/datasets/inspect_truth.py` on the downloaded files)

| Field | egypt_labs (260 JPG, Train/Test) | arabic_rx | clinocr (384 rows, 6 subsets × train/test parquet) |
|---|---|---|---|
| test_name / value / unit / reference_range | derivable (printed; **no label files** found) → 40-report queue, `todo` | not downloaded (Kaggle credentials) | **none** (no field labels) |
| flag | derivable where printed | not downloaded | none |
| report_date / organization | derivable | not downloaded | none (in the transcript only) |
| medications[].* | n/a | not downloaded (`all_clean_prescription.csv` expected) | none |
| full text | none | not downloaded | **`ground_truth`** column: verbatim transcription per image → scores `raw_text` (CER) |
| document_type | lab (all) | prescription | not given; templates classified by keyword (draft) |
| grouping for the split | per file | per prescription | **`template`** (16 templates; template-aware split: `group_id = clinocr_t<n>`) |
| PHI-like column names | — | — | none (columns: doc_id, image, ground_truth, subset, template, sample, homo_id, hetero_id) |

`derivable` means the value is visible on the document but no machine-readable key exists yet. It counts only once it has been human-verified.

---

## What I searched

English: Saudi lab report dataset images · Saudi prescription images dataset · Arabic medical prescription handwritten dataset Kaggle · Al-Qassim prescription study DOI · Arabic medical report dataset OCR clinical documents · Arabic medical terms corpus huggingface drug names · Arabic document understanding benchmark KITAB-Bench · ClinOCR-Bench (×2) · Bilingual Medical Prescriptions Arabic English kaggle · MedDocBench bilingual · Masader medical · discharge summary template docx · HEIC document images dataset receipts · SFDA registered drugs list open data · radiology report images dataset OCR · vaccination card images dataset OCR · sample lab report PDF Saudi Al Borg/Al Mokhtabar · Saudi lab report OCR deep learning paper · multi-page medical documents dataset · Misraj-DocOCR licence

Arabic: نموذج تقرير مختبر PDF · نموذج وصفة طبية السعودية · تقرير تحاليل طبية dataset عربي · نموذج تقرير طبي وورد docx · ملخص خروج المريض نموذج · تقرير أشعة نموذج PDF عربي · شهادة تطعيم نموذج صحتي · open.data.gov.sa وزارة الصحة بيانات مفتوحة مختبرات

Not reached: KACST, SDAIA and KAUST repositories, and IEEE DataPort beyond search snippets. The MOH open-data library holds only aggregate statistics (counts of tests, staff, budgets), not documents.

## Summary verdicts

| Gap | Verdict |
|---|---|
| 1 Saudi documents | **No public data.** Needs your own collection plus data requests |
| 2 Arabic body / Hijri | **Partly covered** (1 vendor demo, 1 Hijri form; corpora for synthetic data) |
| 3 Native PDF / docx | **Partly covered** (eval-only templates; synthetic for the rest) |
| 4 HEIC / multi-page | HEIC: **no public data, script provided**. Multi-page: **partly** |
| 5 Radiology / discharge / vaccination | Vaccination **partly**; radiology and discharge **no Arabic public data** |
| 6 Answer keys | egypt_labs **missing**, so 40-doc queue. arabic_rx and clinocr: **verify locally** |
| 7 Licences | See `data/external/LICENCES.md`. 2 of 3 core datasets have an **unknown** data licence |
