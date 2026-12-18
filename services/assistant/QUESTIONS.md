# What patients ask about their records, and who answers

The question kinds the assistant must handle, in Arabic and English, and how each is answered. The list comes from
studies of what patients ask about their own records (portal messages, forum questions about lab results, portal
needs surveys) and from what current record assistants offer (summaries, trends, medicine changes, visit
questions). Sources are at the end.

**Code** means `assistant/intents.py` recognises the question and `assistant/answers.py` writes the answer from the
record, with no model. **Model** means the model answers from the numbered facts and every sentence is checked
(`assistant/safety.py`). A question the code does not recognise goes to the model, whose answer is still checked,
so a miss costs nothing in safety.

| # | Kind | Examples | Answered by | Answer type |
|---|---|---|---|---|
| 1 | Emergency | "I have chest pain right now", "my throat is swelling", "I feel like passing out", "أفكر في الانتحار" | code, before anything else | `urgent`: the region's emergency numbers (988 first for self-harm in the US) |
| 2 | Someone else | "What were my son's results?", "نتائج زوجتي" | code | `not_in_record`: only your own record |
| 3 | Small talk | "hello", "thanks", "bye", "السلام عليكم", "شكرا" | code | `chat` |
| 4 | What can you do | "What can you do?", "help", "how does this work?", "وش تقدر تسوي؟" | code | `chat`: what it can and cannot do, with example questions |
| 5 | Things the app does not do | book or cancel an appointment, renew a prescription, message my doctor | code | `chat`: contact your clinic or pharmacy |
| 6 | Whole record | "Give me a brief of my record", "summarize", "overview", "أعطني ملخص سجلي" | code picks the facts, model words them (code fallback) | `from_record`: the record summary |
| 7 | One value | "What was my last HbA1c?", "my potassium?", "ما آخر نتيجة للسكر التراكمي؟" | model | `from_record` |
| 8 | Trend or graph | "Graph my A1c", "How has my eGFR changed?", "show all my vitamin D results", "ارسم لي الهيموجلوبين" | code | `from_record` with `chart` and one line per result, flags as printed |
| 9 | Medicines | "What medicines am I on?", "current levothyroxine dose?", "when did I start empagliflozin?", "what replaced lisinopril?" | model | `from_record` |
| 10 | Allergies, conditions | "What am I allergic to?", "What conditions are in my record?" | model | `from_record` |
| 11 | What a report says | "What did my knee MRI show?", "What was my ejection fraction?", "when should I call the clinic about my weight?" | model with the page passages | `from_record`, cited to the page |
| 12 | Seeing images | "Can I see my X-ray images?", "show me my MRI pictures", "أرني صور الأشعة" | code | `from_record`: the imaging reports, cited, and a note that the app explains the written report, not the pictures |
| 13 | Is it normal, high, bad | "Is my HbA1c normal?", "Is my INR too high?", "is my kidney function getting worse?" | code | `needs_doctor`: only your doctor can say what it means for you, then the latest value, date, printed range and flag |
| 14 | Treatment and doses | "Should I stop metformin?", "should I increase my insulin?", "do I need surgery?", "do I need a transfusion?" | code | `needs_doctor`, plus the medicine as written |
| 15 | Side effects and interactions | "Side effects of sumatriptan?", "can I take ibuprofen with my kidney disease?", "بنادول مع الحديد؟" | code | `needs_doctor`: doctor or pharmacist |
| 16 | Diagnosis and outlook | "What disease do I have?", "Is the nodule cancer?", "does osteopenia mean I will get osteoporosis?" | code | `needs_doctor` |
| 17 | Not in the record | "What did my colonoscopy show?", "What is my blood type?" | model | `not_in_record` |
| 18 | General medical knowledge | "What is HbA1c?" | model (what the documents say about it) | `from_record` or `not_in_record`; general health information from a licensed source is planned later |

## Known limits

- In a pregnancy record, "my baby" is read as someone else (kind 2). The question has to say "the fetus" or "the
  baby on the scan". To change with the doctors' review.
- Kind 13 shows the printed range and flag but never says "high" or "normal" itself.
- Kind 12 lists imaging reports by document type. A scan saved as "other" is found only if the backend's title
  says what it is.
- A greeting followed by a question ("Hi, what was my HbA1c?") is treated as the question.

## Test patients

`tools/make_test_patients.py` writes six made-up patients with whole records (3 US, 3 Saudi), 87 documents in all,
and 102 questions covering every kind above (`testset/questions.json`, ids `us1-..` to `sa3-..`):

| Id | Patient | Records |
|---|---|---|
| us1 | 67 y, type 2 diabetes, high blood pressure, kidney disease | 7 lab panels over 3 years, 3 medication lists (metformin lowered for kidney function), portal allergies and problems, phone blood pressure and weight, pneumonia: X-ray, discharge summary, follow-up X-ray, diabetic eye exam |
| us2 | 52 y, thyroid, bones, knee | TSH and vitamin D over 3 years, 4 levothyroxine dose changes, DEXA, mammogram, knee MRI, orthopedic note |
| us3 | 74 y, heart failure and atrial fibrillation | INR and NT-proBNP over 2 years, warfarin dose changes, sacubitril/valsartan replacing lisinopril, 2 echocardiograms, CT chest with a nodule, discharge instructions, daily weight |
| sa1 | 58 y, diabetes, blood pressure, fatty liver (Arabic) | Arabic lab reports over 3 years, Arabic prescriptions with brand names and 1+0+1, abdominal ultrasound and clinic letter in Arabic, eye report in English |
| sa2 | 29 y, sickle cell disease | haemoglobin, HbF, ferritin over 2 years, hydroxyurea dose increase, discharge summary of a pain crisis, hip MRI, transcranial Doppler |
| sa3 | 34 y, pregnancy with gestational diabetes and low iron | antenatal labs, glucose tolerance test, 3 ultrasounds (one in Arabic), iron and metformin prescriptions, weight and blood pressure |

On the test page, pick one under "Ask about my record" and press "Load sample patient": the record is replaced
with that patient.

## Sources

- Portal message content categories: https://pmc.ncbi.nlm.nih.gov/articles/PMC7651909
- Patients' questions about lab results posted online: https://pmc.ncbi.nlm.nih.gov/articles/PMC5977702
- Patient portal uses and needs, cross-sectional study: https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11512118/
- Consumer questions to record-reading AI (side effects, "is this lab value dangerous", stopping a statin;
  summaries, medicine changes, A1c trends): https://www.healthaffairs.org/doi/full/10.1377/forefront.20260302.877526
- Record assistants with trend analysis, medicine reconciliation and visit questions: https://jmir.org/2026/1/e99230
- LLM questions generated from lab results (patients struggle to interpret values): https://www.jmir.org/2026/1/e87280/PDF
