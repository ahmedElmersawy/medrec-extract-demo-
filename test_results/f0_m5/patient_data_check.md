# Patient-data check (local OCR, counts only)

OCR ran **locally** (RapidOCR/ONNX, no network) on a seeded sample. No recognised text was printed, saved or sent anywhere. A label counts only if a value follows it on the same line. These are automatic counts: confirm them with the local contact sheet (`data/external/<id>/patient_check/contact_sheet.jpg`, git-ignored) before deciding.

Seed `20261202`, up to 20 images per dataset.

| dataset | sampled | name visible | ID/MRN visible | phone visible | any identifier |
|---|---|---|---|---|---|
| egypt_labs | 20 | 7 | 2 | 2 | 7 |
| arabic_rx | 0 | — | — | — | not downloaded |

Until you clear a dataset, it is excluded from real (API) runs by default (D54).
