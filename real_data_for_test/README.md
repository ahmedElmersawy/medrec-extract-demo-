# Real data for testing

Real documents (not synthetic) from each dataset link, for testing the service yourself: drag any of them into the
tester page (`make try`, http://localhost:8080). Rebuild with:
`uv run python scripts/datasets/make_real_test_folder.py`

**Only this README is in git.** The documents stay on this computer. Some show real patients' details and others
are eval-only, so never upload or share them.

| Folder | What is inside | Kind | Known answers |
|---|---|---|---|
| `egypt_labs__real_lab_reports/` | 5 real lab reports from Egyptian labs ([Mendeley](https://data.mendeley.com/datasets/bygfmk4rx9/2), CC BY 4.0) | phone/scanner images, English body + Arabic/English headers | none yet |
| `clinocr__clinical_scans/` | 12 clinical documents, 2 each: normal, handwriting, poor quality, rotated, tables, mixed ([ClinOCR-Bench](https://huggingface.co/datasets/ClinOCR-Bench/ClinOCR-Bench), MIT, fictional patients) | scanned images | `.txt` = the correct full text |
| `clinocr_templates__word_documents/` | 3 Word documents ([GitHub](https://github.com/ClinOCR-Bench/ClinOCR-Bench/tree/main/templates), MIT) | .docx | — |
| `crelio__arabic_lab_report_broken_text/` | Arabic lab report, 24 pages, dummy patient ([CrelioHealth sample](https://creliohealth.com/assets/all-brochures/smart-reports/SmartReportArabic.pdf), eval-only) | native PDF with a broken Arabic text layer | draft results for pages 6–8 |
| `bahrain_moh__vaccination_certificate/` | Bilingual vaccination certificate specimen ([MOH Bahrain](https://www.moh.gov.bh/Content/Upload/File/637473881841190597-vaccination-certificates-6.pdf), eval-only) | PDF, Arabic + English | expect no invented values (placeholders) |
| `saudi_moh__immunization_schedule/` | Saudi immunization schedule ([MOH](https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Immunization-Schedule.pdf), eval-only) | PDF, Arabic + English | — |
| `saudi_moh__lung_protocol_scan/` | Scanned protocol with a junk OCR layer ([MOH](https://www.moh.gov.sa/Ministry/MediaCenter/Publications/Documents/Lung-Cancer-Screening-Protocol.pdf), eval-only) | scanned PDF (negative test) | document type should be "other" |
| `misraj__arabic_documents/` | 4 Arabic document pages, not medical ([Misraj-DocOCR](https://huggingface.co/datasets/Misraj/Misraj-DocOCR), Apache-2.0) | images, Arabic | `.md` = the correct text |
| `heic__iphone_format_converted/` | 2 of the real ClinOCR scans converted to iPhone HEIC (no public HEIC medical files exist) | .heic | `.txt` = the correct text |

**Could not be included:**
- **arabic_rx** ([Kaggle prescriptions](https://www.kaggle.com/datasets/nooralzoghby/bilingual-medical-prescriptions-arabic-and-english)): needs your Kaggle key in `~/.kaggle/kaggle.json`.
- **KSU sick-leave form** ([link](https://sa.ksu.edu.sa/sites/sa.ksu.edu.sa/files/maradiah.docx)): the file was removed from the site (404).
- **SFDA drug list** ([link](https://www.sfda.gov.sa/ar/node/89193)): manual download, and it's a drug list, not a document to test.
