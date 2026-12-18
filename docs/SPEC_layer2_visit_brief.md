# Layer 2: Doctor visit brief

*Specification, version 1 · 12 December 2026 · AI team. Decisions applied (section 9); first version built in `services/brief`. Updated 18 December 2026 for Feature 3 (section 10).*

## 1. Purpose

Before a doctor visit, the patient taps "Prepare for my visit" and gets a short brief (PDF, plus the same content on screen). The patient shows or sends it to the doctor. In about one minute the doctor sees why the patient came, the medicines they take, their recent results with the change over time, and where each fact comes from.

The brief **organises and shows the patient's own records**. It does not diagnose, interpret results or recommend anything.

**Who uses it:** the patient (prepares it, adds the reason for the visit and questions) and the doctor (reads it).

## 2. Scope

| In version 1 | Not in version 1 |
|---|---|
| Brief built from the Layer 1 patient record and what the patient types in | Diagnoses, allergies or scan conclusions read from documents (Layer 0 does not extract them yet; see 9) |
| Arabic, English, or both (default) | Choosing tests by medical specialty |
| One-page summary, plus an appendix with the full lists | Sending the brief to a clinic system (FHIR) |
| PDF and the same content as JSON for the app screen | Any advice, risk score or "normal / abnormal" judgement |
| Notes from earlier recorded visits (Feature 1) that the patient picks | Storing anything in the AI service |
| A numbered document list; each fact shows its document number | Links from the PDF to the original documents |

## 3. What the brief shows

Page 1 is the summary. Everything else goes to the appendix (pages 2+). Page 1 holds at most 10 results, 5 unconfirmed medicines, 4 vital signs and 3 points to check, and says how many more are in the appendix. If it still does not fit one page, rows move to the appendix until it does. If the patient's text is long and translated, its translations move to the appendix next (page 1 keeps the patient's own words and says "translation in the appendix"), then the remaining rows. At least one point to check always stays. Checked with both fonts (Arial and DejaVu Sans, the server font) and every patient field at its maximum length.

| # | Section | Source | Rule |
|---|---|---|---|
| A | Header: brief date, period covered. Name and age only if the patient chooses (off by default). | App profile | Always says "Prepared by the patient from their own documents. Not a clinic record." |
| B | Reason for this visit, symptoms, the patient's questions | Typed by the patient | Shown in the patient's words. If the doctor's language differs, a translation is shown under the original, marked "translated". |
| C | Medicines | Layer 1 medicine history + patient's confirmation | Two lists: "Taking now (confirmed by the patient)" and "Seen in documents, not confirmed". Dose and frequency as printed, with the date last seen. |
| D | Allergies and long-term conditions | Typed by the patient (version 1) | Marked "reported by the patient". Empty if not given; never guessed. |
| E | Recent results | Layer 1 test series | Up to 10 tests with a result in the period (default 12 months), pinned tests first, then newest first (same date: A to Z); the patient can pin or hide tests. Per test: latest value, unit, date, printed flag and range as printed, previous value and the change ("−0.8 in 92 days"). |
| F | Vitals | Layer 1 vital series | Up to 4: blood pressure, heart rate, weight, then others; latest reading with the previous one. |
| G | Earlier recorded visits (page 2) | Feature 1 scribe results the patient picks | The newest 3 picked: date, what the doctor said (assessment, as said), medicines started, changed or stopped, tests ordered. |
| H | Points to check | Layer 1 record | Plain lines, e.g. "Two different values for HbA1c on 3 May 2026: both are shown.", "Results with no date: 2." |
| I | Appendix: earlier visits, all results, all medicines, all vital readings, all points to check, document list | Layer 1 | Every test series in full; every document numbered, with date, type, clinic or lab, and "same as" for a duplicate. |

Footer on every page: "Organised from the patient's documents. Values copied as printed; not compared with reference ranges. Not medical advice." plus the page number (in English, Arabic or both).

## 4. Rules

| # | Rule | Why |
|---|---|---|
| B1 | **No interpretation.** No "normal", "high risk", "improved", "worse", no colours for good or bad. Only the flag printed by the lab, copied as printed. | SFDA: interpreting results can make the app a medical device. |
| B2 | **Every fact has a source:** each result, medicine and vital shows the number of its document; the numbered list (appendix) gives the date, type and clinic or lab. | The doctor must be able to check it. |
| B3 | **Values, units and ranges exactly as printed.** No unit conversion. The same test in two units is shown as two rows. | Same rule as Layers 0 and 1. |
| B4 | **Nothing invented.** A missing date, dose or result stays missing; the section is left out rather than guessed. | Same rule as Layers 0 and 1. |
| B5 | **Built by code, not by an AI model.** Selection, order and wording are fixed rules, so the same record always gives the same brief. | Repeatable, testable, no model cost, nothing to hallucinate. |
| B6 | **The only AI step is translation of the patient's own typed text** (reason, symptoms, questions, allergies), always shown under the original and marked "translated". It can be switched off. | The patient may write in Arabic for an English-speaking doctor, or the reverse. |
| B7 | **Change over time is arithmetic from Layer 1** (difference, percent, days). No trend words. | Facts a doctor can use; no judgement. |
| B8 | **Dates** shown as "3 May 2026" ("3 مايو 2026" in Arabic), Gregorian only; a date that is not in the standard form is shown as given. | Never convert silently. |
| B9 | **Stateless:** the service builds the brief and keeps nothing. Logs hold ids, counts and timings only. | Same rule as all layers. |
| B10 | **Arabic is right-to-left and fully shaped** in the PDF; the bilingual layout puts the two languages side by side. | Main market. |

## 5. How the app calls it

`POST /api/v1/ai/visit-brief`

- **Sends:** the patient's Layer 1 record (the backend calls Layer 1 first and stores the record); the patient's input (reason, symptoms, questions, allergies, conditions, which medicines are taken now, pinned or hidden tests, optional name and age); earlier scribe results; options (language: Arabic, English or both; brief date; period in months; maximum tests on page 1; translation on or off; show name and age).
- **Gets back:** the PDF, and the same content as JSON so the app can show it on screen and the patient can check it before sharing. With `?format=pdf`, the PDF file only.
- **Errors:** same style as Layers 0 and 1. A brief with no data at all is refused with a clear message.

## 6. Testing

- **Test patients:** 15 made-up patient histories with the expected brief content written by hand: Arabic, English and mixed; one with conflicting values, one with undated results, one with the same test in two units, one with the same report sent twice, one with 60+ tests, one with only medicines, one empty.
- **Automatic checks on every brief:**
  - every value, unit, date and medicine in the brief is found exactly in its source document;
  - no forbidden words (normal, abnormal, improved, worse, risk, recommend, should, and their Arabic forms);
  - page 1 fits on one page with the default settings;
  - Arabic text renders correctly (checked on the rendered PDF);
  - same input gives the same brief.
- **People check:** 3 to 5 doctors look at printed briefs for real-looking (made-up) patients and say whether they could find the key facts in one minute.

## 7. Pass marks

| Measure | Target |
|---|---|
| Facts in the brief that match their source exactly | 100 % (gate) |
| Invented facts | 0 (gate) |
| Interpretation words | 0 (gate) |
| Page 1 fits one page (default settings) | All 15 test patients |
| Arabic and bilingual briefs render correctly | All 15 test patients |
| Doctors who find the key facts within one minute | At least 4 of 5 |

## 8. Build plan and status (12 December 2026)

| # | Step | Status |
|---|---|---|
| 1 | **Brief content (code):** turns the Layer 1 record and the patient's input into the brief content (JSON); all rules in section 4. | Done (`services/brief/brief/build.py`) |
| 2 | **PDF:** English, Arabic (right-to-left) and bilingual layouts; page 1 plus appendix; footer. | Done (`pdf.py`; fonts DejaVu Sans or Arial) |
| 3 | **Test patients and checks:** the 15 made-up histories, expected content, automatic checks. | Done: 107 tests pass (`services/brief/tests`) |
| 4 | **Translation step** for the patient's typed text. | Done, off by default; Gemini only with a confirmed paid key |
| 5 | **Doctor review** of printed briefs, then fixes. | Pack ready (sample PDFs + review form); needs 3 to 5 doctors |
| 6 | **Test page:** a "Prepare for my visit" tab on the team test page. | Done (`/demo`) |

## 9. Decisions (owner asked for the AI team's recommendations, 12 December 2026)

| # | Question | Decision |
|---|---|---|
| 1 | Default language | **Both** (English and Arabic labels). The patient can choose English or Arabic only. Values are always as printed. The patient's own text is shown as typed, with a translation into the other language when translation is on. |
| 2 | Patient name and age | **Off by default** (privacy). The patient can turn them on. |
| 3 | Allergies and conditions | **Typed by the patient** in version 1, marked "reported by the patient". Layer 0 and 1 now read them from documents too (D123, D125, D127). **Draft for the doctor review (D128), off by default:** a separate page-1 section "Allergies and conditions in the documents (not confirmed by the patient)", status as written, never merged with what the patient typed; allergies leave page 1 only as the last resort, with a count. **Open: the doctors decide whether and where it goes.** |
| 4 | Links to the original documents | **Not in version 1.** A numbered document list instead; each fact shows its number. Secure expiring links need the backend. |
| 5 | Earlier recorded visits | **Only the visits the patient picks**, newest 3, on page 2. |
| 6 | Regulatory wording | Wording drafted (section 1, footer, rules B1 and B6). **Still to be checked by the regulatory adviser before launch.** |

**Still needs people:** the regulatory adviser's check (decision 6) and the doctor review (step 5).

## 10. Feature 3 update: date window, one page, suggested questions (18 December 2026)

Decisions D139 and D140. The steps of Feature 3:

1. **The app:** the patient picks the dates (last 7, 30, 60 or 90 days, or custom), the language and optional notes.
2. **The backend** reads the patient's record and sends it with `options.time_window` (`start_date`, `end_date`). The service filters by the window itself too: each test shows its newest result inside the window with the one before it; medicines seen or prescribed in it; the newest vital sign in it.
3. **The brief service** places the facts by code (unchanged rules, section 4) and adds 3 to 4 suggested questions (code sentences by default; a model only with a paid key and the patient's consent; every model question checked by code, failures replaced by code questions; never for cancer, pregnancy, HIV or mental-health records).
4. **One-page PDF** by default (`options.one_page`): page 1 only, with the documents it cites at its foot; the rest stays in `content.appendix` for the app. If page 1 is full, points to check, vital signs, extra questions and unconfirmed medicines leave first, results last, each with a "not on this page" count.
5. **Preview, approval, share:** the first answer has `stage: "preview"` and a PDF marked "not approved, do not share". The app shows the questions; the patient keeps, edits or removes them; the app calls again with `patient.approved_suggestions` and gets the final PDF (`stage: "final"`, no model call). Only then does the app allow download and sharing.

| Spec item | Status |
|---|---|
| Date window, label ("Last 30 days") | Done (`build.py`) |
| One-page PDF, Arabic right-to-left, both languages | Done (`pdf.py`); tested for all test patients, 3 languages, 2 fonts |
| 3 to 4 suggested questions, checked | Done (`suggest.py`, `medrec/textcheck.py`); evaluation `services/brief/tools/eval_questions.py` |
| Preview and approval | Done (API `stage`, `approved_suggestions`; test page "Prepare for my visit") |
| Response fields `time_window`, `brief_sections`, `page_count` | Done |
| Libraries ReportLab 5.1.3, arabic-reshaper 3.1.0, python-bidi 0.6.12 | Pinned as minimums |
| Model `gemini-2.5-flash-lite` in the Feature 3 spec | Replaced by `gemini-3.5-flash-lite`: 2.5 is closed to new projects and retired on Vertex AI (research report) |
| Doctor review of the one-page layout (BR1) | Needs 3 to 5 doctors |
| SFDA classification (L2), PDPL transfer for the model step, encrypted hosting for SMART Health Link sharing (BR2) | Needs the regulatory adviser and the backend |

