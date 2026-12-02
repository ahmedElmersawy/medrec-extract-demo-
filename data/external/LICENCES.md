# External data licences

These rows come from the public pages as I opened them on 2026-12-02. They are not legal advice. Rows marked **ASK** need an answer from the data owner or a lawyer before any commercial use.

| Name | Link | Licence (exact, with link) | Commercial use? | Redistribution? | Attribution? | Real patient docs? | Notes |
|---|---|---|---|---|---|---|---|
| egypt_labs: Clinical Laboratory Test Reports | https://data.mendeley.com/datasets/bygfmk4rx9/2 | CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/ | yes | yes | yes (cite DOI 10.17632/bygfmk4rx9.2) | **yes**: real reports from 24 Egyptian labs | The page does not say whether patient details are redacted. Check for PHI locally. A CC licence does not settle personal-data obligations. **ASK** the authors whether consent or de-identification was applied. |
| arabic_rx: Bilingual medical prescriptions [Arabic & English] | https://www.kaggle.com/datasets/nooralzoghby/bilingual-medical-prescriptions-arabic-and-english | **unknown**: the licence field did not render in what I could read | unclear | unclear | unclear | likely yes (handwritten/printed prescriptions; redaction not stated) | **ASK** the uploader through Kaggle. Read the licence on the live Kaggle page and record it here. Pin the version, because the dataset is "actively being expanded". |
| clinocr: ClinOCR-Bench | https://github.com/ClinOCR-Bench/ClinOCR-Bench (paper: https://arxiv.org/abs/2607.03650) | **dataset: unknown**. The paper is CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/) | unclear | unclear | yes (cite paper) | no (described as "protected health information-free") | The GitHub repo was not readable from here. Check its LICENSE file. If the data carries NC terms, it is eval-only for a commercial product. **ASK** Enshuo Hsu / Kirk Roberts (UTHealth Houston). |
| KSU sick-leave regulation and forms | https://sa.ksu.edu.sa/sites/sa.ksu.edu.sa/files/maradiah.docx | none stated | unclear | no (treat as eval-only) | — | no (blank form) | Government regulation text hosted by a university. |
| CrelioHealth Arabic Smart Report sample | https://creliohealth.com/assets/all-brochures/smart-reports/SmartReportArabic.pdf | proprietary: the document carries a copyright and no-reproduction notice | no | **no** | — | no (dummy patient) | `eval-only`, do not redistribute. Copy kept in `data/external/` only. |
| Bahrain MOH COVID-19 vaccination certificate specimen | https://Www.moh.gov.bh/Content/Upload/File/637473881841190597-vaccination-certificates-6.pdf | none stated | unclear | no | — | no (placeholder values) | `eval-only`. |
| MOH Saudi immunization schedule | https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Immunization-Schedule.pdf | none stated on the PDF | unclear | no | — | no | `eval-only`; use as vocabulary. |
| MOH Saudi Vaccination Follow-up guide | https://www.moh.gov.sa/eServices/cards/Documents/Vaccination-Follow-up.pdf | none stated | unclear | no | — | no | `eval-only`. |
| MOH Saudi Lung Cancer Screening Protocol | https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Lung-Cancer-Screening-Protocol.pdf | none stated | unclear | no | — | no | Negative text-layer test only. |
| SFDA drugs list (open data) | https://www.sfda.gov.sa/ar/node/89193 · https://sfda.gov.sa/en/open-data | No named licence seen. The open-data page says the data "can be used freely by any individual without technical, financial, or legal restrictions". | probably yes, but **unclear** | unclear | unclear | no | That line is a generic definition, not a licence grant on the file. **ASK** SFDA through the open-data "data sharing request" channel. |
| Misraj-DocOCR | https://huggingface.co/datasets/Misraj/Misraj-DocOCR | Apache-2.0 (dataset card YAML) — https://www.apache.org/licenses/LICENSE-2.0 | yes | yes | yes (keep NOTICE) | no (not medical) | Arabic OCR control set. |
| KITAB-Bench | https://mbzuai-oryx.github.io/KITAB-Bench/ | unknown | unclear | unclear | yes (cite ACL 2025 Findings) | no | Check the HF card before use. |
| TheArabicPile_Medical | https://huggingface.co/datasets/premio-ai/TheArabicPile_Medical | CC BY-NC 4.0 — https://creativecommons.org/licenses/by-nc/4.0/ | **no** | yes (non-commercial) | yes | no | Research and synthetic-vocabulary use only. |
| AHD: Arabic Healthcare Dataset | https://data.mendeley.com/datasets/mgj29ndgrk | unknown (licence field not rendered) | unclear | unclear | unclear | no (scraped Q&A) | Check the Mendeley page. |
| PEACH EN–AR healthcare corpus | https://data.mendeley.com/datasets/5k6yrrhng7/2 | unknown | unclear | unclear | unclear | no | Check the Mendeley page. |
| IU-Xray / Open-I reports | https://pmc.ncbi.nlm.nih.gov/articles/PMC5009925 | not checked | unclear | unclear | yes | de-identified real reports | Check the Open-I terms before use. |
| Australian Commission sample discharge summary | https://www.safetyandquality.gov.au/publications-and-resources/resource-library/sample-discharge-summary-template-draft-national-guidelines-screen-presentation-discharge-summaries | not checked (site copyright page not opened) | unclear | unclear | likely | no | `eval-only` until checked. |
| template.net discharge templates | https://www.template.net/editable/89337/undefined | site terms; the page says "No Attribution required" | unclear | unclear | no | no | Read the template.net licence before redistributing. |
| Al-Qassim prescription scans (not public) | https://doi.org/10.1177/2050312120977153 | article CC BY-NC 4.0; data unreleased | — | — | — | **yes** | Data request only: Nazmus Saquib, a.saquib@sr.edu.sa. |

## Open questions for the owner or a lawyer

1. `arabic_rx` and `clinocr`: what is the actual data licence, and does it allow evaluating a commercial product?
2. `egypt_labs`: CC BY 4.0 covers copyright. Does processing these real lab reports raise personal-data obligations under PDPL or Egyptian law? (Lawyer.)
3. SFDA open data: does the open-data definition apply to the drug-list file as a licence? (SFDA.)
4. Vendor and government samples: is it acceptable to keep local eval-only copies? (Lawyer. These are currently treated as do-not-redistribute.)
