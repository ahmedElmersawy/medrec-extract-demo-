# Medical Records AI: progress report

*Work from 1 to 10 December 2026. Status on 10 December 2026.*

## Summary

- **Layer 0 (reading documents) is built and tested.** It turns PDFs, photos, Word files and health data files into one standard JSON. Only one decision is left: which AI model to use in production. That needs paid API keys.
- **All the ways a patient can bring records in are built.** These are: camera scan, upload, "Share to app", FHIR files, health QR codes and links, the Apple Health export, email forwarding and WhatsApp. Each one returns the same JSON.
- **Layer 1 (patient record and timeline) is built.** It puts all of a patient's documents into one record: a timeline, each test over time, the medicine history and vitals.
- **517 automated tests pass.** All the work is in the GitHub repository, except Layer 1, which is ready but not committed yet.

## Product plan (order agreed on 9 December 2026)

| Layer | What it does | Status |
|---|---|---|
| 0. Ingestion | Reads every document and file into one JSON | **Built**; model choice waits for paid keys |
| 1. Patient record and timeline | One record per patient: timeline, tests over time, medicines, vitals | **Built** (10 Dec) |
| 2. Doctor visit brief (PDF) | A short summary the patient takes to the doctor | Next |
| 3. Visit recorder / scribe | Records the visit and writes notes | Later |
| 4. Assistant and plain-language summaries | Answers questions; explains reports in simple words | Later (a first translator is built and parked) |

## What we did

### 1. Foundations (1–2 December)

- We reviewed the Feature 0 specification and wrote down the decisions (D32–D55).
- We built one shared data format for every layer, and a checker that rejects any JSON that breaks it.
- We built a generator of made-up medical documents with known correct answers, so we could test without real patient data.

### 2. Layer 0: reading documents (2–9 December)

- **Files it reads:** PDF (digital, scanned or mixed); photos (JPEG, PNG, WEBP, HEIC from iPhone, AVIF); multi-page fax (TIFF); Word (.docx); and one report sent as several photos.
- **How it reads:** pages that already contain text are read from that text. Scanned pages and photos go to an AI vision model. It works with Arabic, English and mixed documents.
- **AI models:** it can use Anthropic (Claude), OpenAI, Google Gemini or OpenRouter, with a backup model from a different provider if the main one fails.
- **Safety rules:** values are copied exactly as printed and never changed or guessed. Units and Hijri dates are not converted. The model never judges results as normal or abnormal. Unclear results are flagged "needs review".
- **Privacy and security:** nothing is saved to disk. Logs never contain document text, names or values. Keys come only from the environment. Unsafe links are blocked. Every bad file is refused with a clear message.
- **Speed (service only, without the AI model):** about 1,650 files a minute with 2 workers, and no errors under load. Each container needs 1.5 GB of memory.

### 3. Test data and first model test (1–8 December)

- **Test plan:** 543 documents in 13 groups, including lab reports, prescriptions, radiology, discharge summaries, bad photos, non-medical files and files that must be refused.
- 201 of them are real documents from public datasets. 100 contain real names: these are kept out of git and may only go to paid APIs that don't train on data.
- 109 are locked away for the final score.
- **Tools:** we built a labelling page, a scorer and a local tester page.
- **Pass marks set before the test:** a model fails if more than 2 % of documents have a wrong value that is not flagged.
- **First test on 105 real documents (3 December), estimated paid cost:**

| Model | Text read correctly | Errors | Cost for 105 files |
|---|---|---|---|
| Gemini 3.5 Flash-Lite | 91.9 % | 1 | $0.24 |
| Claude Haiku | 92.2 % | 0 | $0.07 |
| Claude Sonnet | 91.6 % | 0 | $1.50 |
| Claude Opus | 93.8 % | 0 | $3.03 |

All four models read clear and poor scans well. The hardest case is a page that mixes print and handwriting: every model read only 62–69 % of it. The full paid comparison on 418 files (about $20–30 in total) is ready to run when the keys arrive.

### 4. How records reach the app (9 December)

The research found that in Saudi Arabia and the Gulf, records reach a consumer app through the patient's phone. No hospital or government system offers an API that apps like ours can use. So we built every phone channel:

| Channel | Status |
|---|---|
| Camera scan, photo and file upload | Done |
| "Share to app" from WhatsApp, Sehhaty, hospital and lab apps | Done on Android; iPhone needs the native app |
| FHIR health files | Done (read by code, no AI cost) |
| Health QR codes and links (SMART Health Cards and Links) | Done; signatures are checked |
| Apple Health export (vitals and clinical records) | Done; a new vitals section was added to the JSON |
| Email forwarding | Done; needs an email provider and domain |
| Letter asking a hospital for the patient's records (Arabic and English, under the PDPL) | Done; a lawyer must check the wording |
| WhatsApp Business bot | Done and switched on in the test server; needs a Meta account and the lawyer's OK |
| Installable test app on the phone | Done |

### 5. Layer 1: patient record and timeline (10 December)

The backend sends all of a patient's Layer 0 documents, and the service returns one record. It uses no AI model and stores nothing.

- **Timeline:** all documents, newest first.
- **Tests over time:** the same test is matched across labs and languages. For example, "HbA1c", "Glycated hemoglobin" and the Arabic name all become one test. The record shows only the change from the previous result, for example "−0.8 (−11.1 %) in 92 days". It never says "better" or "worse".
- **Medicines:** a history of each medicine, with dose changes and the first and last time it appears.
- **Vitals:** blood pressure, heart rate, weight and others over time.
- **Safety rules:** units are never converted. Missing dates are never guessed. The same report sent twice is counted once. Different values on the same day are both kept and flagged.

## Reports written

- Feature 0 review, dataset and labelling reports, and test results with charts.
- Load test.
- Pass marks for the model comparison.
- "Patient data intake channels", in a long and a short version (Word).
- Layer 0 handover notes for the backend team.
- Layer 1 design notes.

## Left to do

| Item | Who |
|---|---|
| Paid API keys, then the full model comparison and choice of model (about $20–30) | Owner, then AI team |
| Final score on the 109 locked documents | AI team, with the owner's OK |
| Agree the JSON format with the backend team | Backend and AI team |
| Provider data terms (no training on data, no data kept) and the PDPL rules for sending documents abroad | Owner, lawyer |
| Legal set-up: patient consent, SDAIA registration, hosting inside Saudi Arabia | Owner, lawyer |
| Replace the development keys that were exposed (Kaggle, Gemini) | Owner |
| WhatsApp: Meta Business account and keys, and the lawyer's OK | Owner, lawyer |
| Email: choose the provider and domain | Owner, backend |
| Lawyer to check the request letter | Lawyer |
| Native app: iPhone "Share to app", live Apple Health and Health Connect | App team |
| Test with a real hospital FHIR file and a real health link | AI team |
| Build the Docker image and run a short load test with the real model | AI team, DevOps |
| Commit Layer 1, then build Layer 2: the doctor visit brief (PDF) | AI team |
