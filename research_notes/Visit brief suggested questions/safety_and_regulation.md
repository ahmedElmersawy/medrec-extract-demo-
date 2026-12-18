# Safety and regulation of LLM-suggested "questions to ask your doctor" on a pre-visit PDF (US first, then Saudi Arabia and the Gulf)

Research date: 18 Dec 2026. These are research notes, not legal advice. Items marked [ADVISER] need a regulatory or privacy adviser's sign-off. "Binding" means statute or regulation. "Guidance" means nonbinding agency guidance unless stated otherwise.

## Q1. US FDA: is this feature a device or clinical decision support (CDS), and what has FDA said about generative AI?

### Takeaway
FDA's CDS guidance does not cover this feature. Both the 2022 version and the revision issued 6 Jan 2026 (corrected 29 Jan 2026) apply only to software for health care professionals (HCPs), and neither says anything about patient-facing tools or AI. The nearest FDA policy is the 2022 "Policy for Device Software Functions and Mobile Medical Applications". It places software that helps patients "document, show, or communicate to health care professionals regarding potential medical conditions" and simple record-organizing tools under enforcement discretion, or outside the device definition. A tool that only rephrases the patient's own record facts as neutral questions fits that policy best. Device risk rises sharply if the output interprets data, implies a diagnosis, or suggests changing treatment. FDA has no generative-AI-specific rule for patient-facing tools.

### Cited Findings
- **2026 revision.** FDA issued the revised CDS guidance on 6 Jan 2026 and reissued it on 29 Jan 2026 with a minor correction to pp. 13–14. It supersedes the 2022 CDS guidance and is labeled "Contains Nonbinding Recommendations". — [HHS guidance repository copy](https://www.hhs.gov/guidance/sites/default/files/hhs-guidance-documents/FDA/Guidance-Clinical-Decision-Software_5.pdf); [FDA Law Blog, 8 Jan 2026](https://www.thefdalawblog.com/2026/01/a-busy-day-in-the-cdrh-neighborhood-updates-to-the-cds-and-general-wellness-guidance-documents/)
- **Scope is HCP-only.** The 2026 CDS guidance "continues to focus exclusively on HCP-facing CDS". It sets no new policy for patient decision support, health chatbots or symptom checkers, and it "is silent on AI" even though FDA presented the update as AI-focused. Earlier drafts proposed enforcement discretion for some consumer-facing CDS, but the 2022 final guidance dropped it. — [Covington, Jan 2026](https://www.cov.com/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **Single recommendations and documentation tools.** The 2026 changes add enforcement discretion for software that gives one recommendation when only one is clinically appropriate, and for some clinical documentation tools with a provider in the loop. Both apply to HCP-facing software only. Recommendations must rest on "well-understood and accepted sources". — [Covington](https://www.cov.com/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **Companion wellness update.** FDA also revised the General Wellness guidance on 6 Jan 2026. It widened what can count as wellness (for example, non-invasive estimates of blood pressure or glucose) on conditions: no disease claims, no prompting of specific clinical action, no notifications that "characterize the output as abnormal", and no clinical thresholds. — [FDA Law Blog](https://www.thefdalawblog.com/2026/01/a-busy-day-in-the-cdrh-neighborhood-updates-to-the-cds-and-general-wellness-guidance-documents/)
- **Existing patient-facing policy.** "Policy for Device Software Functions and Mobile Medical Applications" was issued 28 Sep 2022 (first issued 2013) and is nonbinding. Text extracted from FDA's PDF lists these patient-facing functions under enforcement discretion — [FDA guidance PDF](https://www.fda.gov/media/80958/download):
  - "Software functions that provide patients with simple tools to organize and record their health information … without providing recommendations to alter or change a previously prescribed treatment or therapy." This includes tools for patients with chronic disease to record measurements "and share this information with their health care professional".
  - "Software functions that are specifically marketed to help patients document, show, or communicate to health care professionals regarding potential medical conditions."
  - "Software functions that use a checklist of common signs and symptoms to provide a list of possible medical conditions and advice on when to consult a health care professional."
  - Patient-specific "screening, counseling, and preventive recommendations from well-known and established authorities".
  - Functions that "interact with personal health record (PHR) systems" are on the not-a-device / enforcement-discretion side.
- **No chatbot rule as of 2026.** FDA has not issued guidance on which generative AI tools, including consumer chatbots, are devices. A Bipartisan Policy Center paper (reportedly Aug 2026) makes this point. Commentators say a patient-facing chatbot that addresses a disease, or a tool that produces a differential diagnosis, is likely a device function. — [BPC](https://bipartisanpolicy.org/report/modernizing-fda-oversight-of-clinical-ai-recommendations-for-congress-and-the-fda/); [Citeline commentary](https://insights.citeline.com/medtech-insight/perspectives/when-ai-becomes-a-medical-device-fda-boundaries-for-patient-facing-health-tools-QICAHCWLUJADBGL6C47I6LJ5ZQ/) (secondary sources, not FDA documents)
- **Planned revision.** Covington reports that FDA plans to revise its device software policy in FY2026, which may cover the line between symptom checkers and regulated patient decision support. — [Covington](https://www.cov.com/news-and-insights/insights/2026/01/5-key-takeaways-from-fdas-revised-clinical-decision-support-cds-software-guidance)
- **Digital Health Advisory Committee, 6 Nov 2025.** The committee met on "generative AI-enabled digital mental health medical devices". It discussed benefits, risks, premarket evidence and postmarket monitoring. FDA staff stressed robust postmarket monitoring for generative AI therapeutics. Press coverage reported that FDA had authorized more than 1,200 AI-enabled devices and none for mental health. — [FDA DHAC page](https://www.fda.gov/medical-devices/digital-health-center-excellence/fda-digital-health-advisory-committee); [Psychiatric Times, 13 Nov 2025](https://www.psychiatrictimes.com/view/fda-committee-meets-on-generative-ai-digital-mental-health-devices); [ABA summary](https://www.americanbar.org/groups/health_law/news/2025/fda-genai-digital-mental-health-devices-meeting/)

### Inferences
- **Best-fit classification.** Neutral prompts drawn only from facts already in the patient's record fit the 2022 enforcement-discretion categories: "organize and record their health information" and "communicate to health care professionals". Example: "Your LDL was 162 mg/dL on 3 Mar. You could ask: what does this mean for me, and should anything change?" The output goes to the treating physician, who remains the decision-maker.
- **Wording that moves it toward a device.** Device risk rises when output:
  - interprets values ("your kidney function is declining");
  - names a possible diagnosis that is not already in the record;
  - suggests starting, stopping or changing a medicine or dose;
  - flags values as abnormal using the tool's own thresholds;
  - triages urgency.

  Two signals point this way. The 2026 wellness guidance bars "characterize the output as abnormal" and clinical thresholds, which shows FDA treats that kind of language as device-like. The enforcement-discretion text also excludes recommendations "to alter or change a previously prescribed treatment".
- **CDS criteria do not help.** The Section 520(o)(1)(E) non-device CDS exemption requires an HCP user, so a patient-facing feature cannot rely on it, under either the 2022 or 2026 CDS guidance.
- **Enforcement discretion is not an exemption.** It is FDA policy, not statute, and FDA can revise it. The FY2026 software policy revision is worth tracking. [ADVISER] Get a written intended-use statement and a regulatory memo before US launch.

### Gaps
- I did not verify FDA's Jan 2025 draft guidance "Artificial Intelligence-Enabled Device Software Functions: Lifecycle Management and Marketing Submission Recommendations", or whether it was finalized in 2026. It matters only if the feature is treated as a device.
- I found no FDA statement that specifically addresses LLM-generated questions or pre-visit summaries for patients.
- I could not confirm whether FDA has published the FY2026 device software policy revision as of Dec 2026.
- Some search results carried 2026 dates I could not verify, such as the BPC paper (Aug 2026). Treat them as secondary.

## Q2. US privacy and AI-disclosure law: sending record data to an LLM vendor and labeling AI-written text

### Takeaway
Two laws are most relevant for a consumer (non-HIPAA) app:
- the **FTC Health Breach Notification Rule** (binding regulation, amended effective 29 Jul 2024), which treats unauthorized disclosure of health data as a "breach";
- **Washington's My Health My Data Act** (binding statute), which requires consent to collect and separate consent to share, and gives consumers a private right of action.

The state AI-disclosure laws mostly bind licensed providers and facilities, not consumer apps:
- California AB 3030 (effective 1 Jan 2025);
- Texas TRAIGA (HB 149, effective 1 Jan 2026) and SB 1188 (effective 1 Sep 2025);
- Utah HB 452 (mental health chatbots);
- Illinois HB 1806 (AI therapy ban).

Still, they set a clear expectation: label AI-generated patient text and tell users how to reach a human.

### Cited Findings
- **FTC HBNR amendments.** The FTC voted 3–2 on 26 Apr 2024 and published the final rule on 30 May 2024, effective 29 Jul 2024. The amendments explicitly cover health apps and similar technologies not covered by HIPAA. A "breach of security" includes disclosing users' identifiable health information without authorization, not only cyber intrusions. Breach notices must name the third parties that received the data. — [Federal Register, 30 May 2024](https://www.federalregister.gov/documents/2024/05/30/2024-10855/health-breach-notification-rule); [Covington Inside Privacy](https://www.insideprivacy.com/health-privacy/ftc-issues-final-rule-to-expand-scope-of-the-health-breach-notification-rule/); [Perkins Coie](https://perkinscoie.com/print/pdf/node/5997)
- **Washington MHMDA (RCW 19.373), binding.** Collecting or sharing consumer health data requires consent unless it is necessary to provide the product or service the consumer requested. Consent to share must be separate from consent to collect. Enforcement runs through the Consumer Protection Act and includes a private right of action (actual damages, trebled up to $25,000). — [WA Senate bill report](https://lawfilesext.leg.wa.gov/Biennium/2023-24/Htm/Bill%20Reports/Senate/1155-S.E%20SBA%20LAW%2023.htm); [IAPP overview](https://iapp.org/resources/article/washington-my-health-my-data-act-overview); [RCW 19.373](https://lawfilesext.leg.wa.gov/Law/RCWPDF/RCW%20%2019%20%20TITLE/RCW%20%2019%20.373%20%20CHAPTER/RCW%20%2019%20.373%20%20COMBINEDCHAPTER.pdf)
- **California AB 3030, binding, effective 1 Jan 2025.** Applies to health facilities, clinics, physician offices and group practices that use generative AI for patient communications about patient clinical information. Requirements:
  - a disclaimer that the message was AI-generated;
  - for continuous online exchanges, the disclaimer stays displayed throughout;
  - clear instructions on how to reach a human provider.

  The disclaimer is not required if a licensed provider reads and reviews the AI output. Medical boards enforce it against physicians. — [FPF analysis](https://fpf.org/blog/fpf-analysis-of-new-requirements-for-generative-ai-use-by-healthcare-entities-in-patient-communications/); [Morgan Lewis, Dec 2024](https://morganlewis.com/pubs/2024/12/california-law-requiring-disclaimers-by-healthcare-providers-using-genai-will-affect-providers-and-genai-developers); [CDPH AFL 25-07](https://www.cdph.ca.gov/Programs/CHCQ/LCP/Pages/AFL-25-07.aspx)
- **Texas.**
  - TRAIGA (HB 149, effective 1 Jan 2026): a provider using AI in relation to a health care service or treatment must disclose it to the patient no later than when the service is first provided.
  - SB 1188 (effective 1 Sep 2025): practitioners using AI for diagnostic purposes must review AI-created records and disclose the use.
  - Secondary sources disagree on which law creates which duty. The attorney general enforces, and there is reportedly no private right of action for non-disclosure alone. — [Fenwick](https://www.fenwick.com/insights/publications/the-new-regulatory-reality-for-ai-in-healthcare-how-certain-states-are-reshaping-compliance); [Enderez Law](https://enderezalaw.com/patient-transparency-and-ai-what-texas-healthcare-providers-need-to-know-about-new-ai-disclosure-laws/)
- **Utah HB 452.** Mental-health chatbots must clearly disclose that they are AI and not human. — [Fenwick](https://www.fenwick.com/insights/publications/the-new-regulatory-reality-for-ai-in-healthcare-how-certain-states-are-reshaping-compliance)
- **Illinois HB 1806** (Wellness and Oversight for Psychological Resources Act, effective 1 Aug 2025). Bans AI-delivered therapy. AI for administrative or supplementary support is allowed with consent. — [Fenwick](https://www.fenwick.com/insights/publications/the-new-regulatory-reality-for-ai-in-healthcare-how-certain-states-are-reshaping-compliance)

### Inferences
- **California and Texas laws likely don't bind the company directly.** As a direct-to-consumer app that is not a provider, the company is probably outside AB 3030 and the Texas provider duties. But clinics that later deploy the product, or that receive the PDF, may be covered. Labeling the PDF "Questions suggested by AI from your records; reviewed by you, not by a doctor" costs almost nothing, meets AB 3030-style expectations, and lowers FTC deception risk. [ADVISER] Confirm coverage, especially if a B2B (clinic-deployed) version is planned.
- **Disclosure to the LLM vendor is a privacy event.**
  - Under HBNR, sending identifiable record data to the vendor without clear user authorization could be an "unauthorized disclosure", and so a reportable breach.
  - Under MHMDA, routing data to a vendor acting as a processor under contract for the requested service is probably not "sharing". I could not verify this from statute text, so treat it as a gap.
  - Mitigations: name the AI vendor and purpose at consent, sign a no-training / zero-retention contract, minimize data (send only the facts needed for the questions, without name, date of birth or identifiers), and log what was sent.
- **Mental-health records.** Records with mental-health content, which Utah and Illinois target, deserve extra caution. A safe default is not to generate questions on psychiatric diagnoses or medicines, or to use fixed templates for them.

### Gaps
- I did not verify MHMDA's processor provisions from statute text.
- I did not check the California CCPA/CPRA "sensitive personal information" rules or the CMIA's reach to consumer apps (Cal. Civ. Code 56.10/56.251 covers some PHR apps). [ADVISER]
- I did not check other consumer-health-data laws (Nevada SB 370, Connecticut amendments) or Colorado's AI Act (SB 24-205; effective date reportedly delayed to 2026).
- Secondary sources conflict on how duties split between Texas TRAIGA and SB 1188.

## Q3. Saudi Arabia: SFDA scope, SDAIA principles, and PDPL rules on health data and cross-border transfer

### Takeaway
SFDA's **MDS-G027 Guidance on Digital Health Products (v1.0, 11 Aug 2025)** uses a decision tree with a key question: does the software "analyze, interpret, or manipulate data beyond basic functions like storage, archiving, communication, or search" for individual patients? It also lists as a **medical device** "an app that helps epilepsy patients track seizure episodes and generates reports for their healthcare providers". That is closer to a pre-visit brief than anything in US guidance. SFDA's line therefore looks stricter than FDA's, and an LLM that reads records and generates patient-specific content could plausibly be found in scope. AI/ML devices also fall under **MDS-G010** (AI/ML-enabled medical devices, v1.0, Jan 2023). On data, the PDPL treats health data as sensitive and controls transfers out of the Kingdom through Article 29 and the Transfer Regulations (updated Sep 2024). SDAIA published draft amendments in 2026 that include localization language.

### Cited Findings
- **MDS-G027 (v1.0, 11 Aug 2025) scope.** Covers SaMD, mHealth apps, DTx, Health IT, telemedicine, wearables, VR/AR, AI/ML and general wellness. Its stated purpose is to clarify "the distinction between what qualifies as a regulated medical device and what falls under general wellness products". Its SaMD decision tree asks whether the software analyzes, interprets or manipulates data "beyond basic functions like storage, archiving, communication, or search", and whether its action is "intended to benefit individual patients". — [SFDA MDS-G027 PDF](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf) (text extracted directly)
- **MDS-G027 non-SaMD examples:**
  - "Educational or informational software that provides general health or medical knowledge without offering patient-specific diagnoses, treatment recommendations, or clinical decisions support."
  - "Communication software used for general interaction between patients and healthcare providers (e.g., secure messaging platforms) that do not analyze or interpret clinical data."

  — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **MDS-G027 mHealth apps that are medical devices.** The list includes "An app that helps epilepsy patients track seizure episodes and generates reports for their healthcare providers". Apps that are not devices include medication reminders "without managing dosage or providing drug-specific recommendations". — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **MDS-G027 on Health IT.** "In general, HIT products are not considered medical devices unless they are specifically intended to analyze or interpret medical information for the purpose of diagnosing, treating, mitigating, curing, or preventing a disease or health condition." — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **MDS-G027 on AI/ML.** "AI/ML-enabled software that meets a medical purpose is typically regulated as SaMD". Extra SFDA requirements cover validation and verification on diverse datasets, data governance, transparency and explainability (documented limitations and biases), risk management, and human oversight with defined HCP roles. — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **MDS-G010 (v1.0, Jan 2023).** Covers AI/ML that diagnoses, manages or predicts disease from medical data. Required documentation: device description, design and manufacturing information, essential principles, risk–benefit analysis, and a post-market surveillance plan. Commentators call its binding status complex. — [SFDA MDS-G010 page](https://sfda.gov.sa/en/guide/guidance-artificial-intelligence-and-machine-learning-aiml-enabled-medical-devices-mds-%E2%80%93-g010); [Asian Bioethics Review (Springer)](https://link.springer.com/article/10.1007/s41649-024-00285-6)
- **Possibly newer MDS-G027 file.** An SFDA URL dated 2026-08 exists for MDS-G027 ([link](https://sfda.gov.sa/sites/default/files/2026-08/MDS-G027.pdf)). I did not check whether it is a revised version.
- **PDPL cross-border transfers.** Governed by Article 29 and the Regulations on the Transfer of Personal Data outside the Kingdom (updated Sep 2024 to streamline transfers in a GDPR-like way). SDAIA issued a Risk Assessment Guideline for transfers in Feb 2025, and transfer risk assessments must cover purpose and legal basis. Health data is sensitive personal data needing a valid legal basis and heightened safeguards. — [Clyde & Co, Mar 2025](https://www.clydeco.com/en/insights/2025/03/update-on-saudi-arabia-risk-assessment-guidelines); [King & Spalding](https://www.kslaw.com/insights/articles/international-personal-data-transfers-under-saudi-arabias-data-protection-law); [Baker McKenzie on SCCs](https://insightplus.bakermckenzie.com/bm/data-technology/saudi-arabia-updates-data-transfer-regulations-and-introduces-the-first-set-of-standard-contractual-clauses)
- **2026 draft amendments.** SDAIA published draft amendments to the PDPL Implementing Regulations (Clyde & Co, Oct 2026). Proposed Art. 23(2) still allows cross-border transfers, but the draft says controllers "shall store Personal Data within the Kingdom", and the amendments could widen registration with SDAIA. This is a draft, not yet binding. — [Clyde & Co, Oct 2026](https://www.clydeco.com/en/insights/2026/10/sdaia-publishes-draft-amendments-to-the-pdpl); [Reed Smith](https://www.reedsmith.com/our-insights/blogs/viewpoints/102o5at/sdaia-consults-on-extensive-amendments-to-the-saudi-pdpl-implementing-regulation/)
- **SDAIA generative AI guidance.** SDAIA's Generative AI Guidelines (Jan 2024; versions for government and for the public) are non-binding. Their principles include transparency, accountability, privacy, human oversight and risk management. SDAIA's separate Deepfakes Guidelines (consultation Sep–Oct 2024, later updated) call for disclosure of synthetic content. — [CMS AI regulation scanner, KSA](https://cms.law/en/int/expert-guides/ai-regulation-scanner/kingdom-of-saudi-arabia); [Arab News](https://www.arabnews.com/node/2642878)

### Inferences
- **SFDA risk is higher than FDA risk.** The epilepsy-report example means "patient app produces a report for the doctor" can be a device in KSA even without AI. An LLM step that "interprets" records adds to that. Lower-risk positioning under MDS-G027 would be:
  - a communication or organization tool that reproduces record facts verbatim, with no interpretation, diagnosis or treatment content;
  - questions built from fixed templates filled with record facts, with the LLM only choosing and phrasing.

  [ADVISER] A KSA regulatory consultant should consider a classification request or pre-submission query to SFDA before launch. The "beyond storage, archiving, communication, or search" test is the crux.
- **PDPL transfer to an LLM provider.** Sending health data to a US-hosted LLM is a cross-border transfer of sensitive data. It needs an Article 29 basis (adequacy, SCCs or another mechanism), a documented transfer risk assessment under the Feb 2025 guideline, and possibly KSA hosting. Plan options: in-Kingdom model hosting (for example, a regional cloud region), or de-identified/minimized payloads. The 2026 draft localization language strengthens the case for in-Kingdom hosting.
- **Prior internal work.** The team has already done PDPL work (internal decisions D119–D122, per project memory). These findings should be reconciled with it.

### Gaps
- I could not fetch MDS-G010's full text, confirm its current version, or check whether SFDA has replaced it.
- I did not check whether the 2026-08 MDS-G027 PDF is a revision.
- I could not verify the exact disclosure wording in SDAIA's Jan 2024 Generative AI Guidelines.
- I did not verify the PDPL Implementing Regulations' specific health-data provisions or Ministry of Health / NHIC rules (for example, National Health Information Center data policies). [ADVISER]

## Q4. UAE: DoH Abu Dhabi and DHA, in brief

### Takeaway
Both emirates have health-AI policies aimed mainly at licensed providers and anyone using emirate patient data:
- Abu Dhabi DoH: AI policy (Apr 2018), superseded or supplemented by the Responsible AI Standard (Oct 2025).
- Dubai DHA: AI in Healthcare Policy (2021).

A consumer app processing UAE patients' data would likely fall under the "users of patient data" scope in Abu Dhabi. Federal health-data localization (Federal Law No. 2 of 2019, ICT in Health Fields) was not verified in this research.

### Cited Findings
- **DoH AI policy (Apr 2018).** Described as the region's first healthcare AI policy. Applies to DoH-licensed providers, pharma manufacturers, insurers, licensed researchers, and any user of Abu Dhabi population or patient data for AI. — [The National](https://www.thenationalnews.com/uae/abu-dhabi-health-department-issues-region-s-first-ai-controls-1.734682); [DoH policies](https://www.doh.gov.ae/en/resources/policies)
- **DoH Responsible AI Standard** (ref. DoH/ST/DDGO/RAI/V1/2025, Oct 2025). Applies across the Abu Dhabi healthcare ecosystem and covers AI-enabled tools, devices, datasets and agents. — [DoH document](https://www.doh.gov.ae/-/media/E9C1470A575146B18015DEBE57E47F8D.ashx)
- **DHA AI in Healthcare Policy** (PDF dated 2022 upload). — [DHA PDF](https://www.dha.gov.ae/uploads/082022/Artificial%20Intelligence%20Policy20228457.pdf)

### Inferences
- **Treat the UAE as a third market.** Before entering, check: (a) the DoH Responsible AI Standard's obligations for "AI agents" and patient-facing tools; (b) federal health-data localization; (c) whether the Ministry of Health and Prevention (MOHAP) or the Emirates Drug Establishment classifies the feature as a medical device.

### Gaps
- I did not read the contents of the Responsible AI Standard.
- I did not verify UAE Federal Law No. 2 of 2019 localization rules or the UAE medical-device classification of software. [ADVISER]

## Q5. Safety literature and recommended guardrails for patient-facing LLM text

### Takeaway
Peer-reviewed evidence shows three recurring failures:
- LLMs propagate or invent clinical facts;
- they make factual errors or omissions in patient-facing simplifications (about 6–7% in a radiology study);
- they produce occasional severely harmful content when output is not reviewed (7.1% of drafts judged to risk severe harm in Chen et al., Lancet Digital Health 2024).

They also state errors with confident wording. The guardrails these findings support (my synthesis below; no regulator has published a guardrail list for this exact use) are: strict grounding, deterministic numeric checks, banned diagnostic and advice language, patient approval, AI labeling, and fixed-template fallbacks.

### Cited Findings
- **Chen et al., Lancet Digital Health, Apr 2024** (DOI 10.1016/S2589-7500(24)00060-8). Six radiation oncologists rated GPT-4 drafts of replies to simulated cancer-patient messages. 82.1% of responses were judged safe and 58.3% acceptable to send unedited. If left unedited, 7.1% (11/156) posed a risk of severe harm and one (0.6%) a risk of death. Authors conclude human oversight is essential. The scenarios were synthetic, not from real patients. — [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11829255/); [Mass General Brigham](https://news.massgeneralbrigham.org/en/pitfalls-and-opportunities-for-generative-ai-in-patient-messaging-systems)
- **Planted-error study, Communications Medicine (Nature portfolio), 2025.** Six LLMs were given clinical vignettes with one fabricated lab value, sign or disease. The models repeated or elaborated on the planted error in up to 83% of cases. Prompt engineering reduced but did not eliminate this. — [Communications Medicine](https://www.nature.com/articles/s43856-025-01021-3)
- **Radiology, 2025.** LLM-simplified CT reports improved patient comprehension, but radiologists found factual errors in 6% and omissions in 7%. — [ASCO AI summary](https://ascoai.org/articles/2025/ai-simplifies-patients-comprehension-of-ct-reports-but-errors-are-possible/)
- **Healthcare (MDPI).** In patient-facing radiology communication, nearly nine in ten safety-critical errors were delivered with "absolute linguistic authority". Model-stated confidence is therefore a poor safety signal. — [Healthcare 14(11):1490](https://doi.org/10.3390/healthcare14111490) (MDPI; lower-tier venue)
- **Stanford pilot, JAMA Network Open research letter, 2025.** An LLM drafted lab-result explanations, and clinicians noted some labs were "not addressed or incorrectly addressed". — [JAMA Netw Open research letter](https://jamanetwork.com/journals/jamanetworkopen/articlepdf/2837938/shah_2025_ld_250182_1755198196.12517.pdf)
- **SFDA's own expectations for AI/ML.** Transparency on limitations and biases, risk management for "unintended outcomes", and defined human oversight. — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **FDA wellness boundary.** The 2026 wellness guidance bars output that characterizes values as "abnormal" or applies clinical thresholds. This is a useful wording guardrail even outside wellness products. — [FDA Law Blog](https://www.thefdalawblog.com/2026/01/a-busy-day-in-the-cdrh-neighborhood-updates-to-the-cds-and-general-wellness-guidance-documents/)

### Inferences (design recommendations for the LLM step; my synthesis, not a regulator's list)
1. **Ground in structured facts only.** Pass the LLM a small structured fact list (lab name, value, unit, date, reference range from the record; medicine name and dose as written; conditions as written), not raw documents. Require every question to cite the fact IDs it uses, and reject any question that cites none.
2. **Verify numbers deterministically.** After generation, extract every number, unit and date from each question and string-match it against the cited facts. Any mismatch drops the question. This targets the planted-error and hallucinated-number failures above (up to 83% propagation; 6% factual errors). Better still, have the LLM output placeholders such as `{fact_12.value}` and fill them in code, so numbers never come from the model.
3. **Ban diagnostic, advice and alarm language.** Use a blocklist plus a classifier pass:
   - no new diagnosis names not in the record;
   - no "abnormal", "dangerous", "worrying" or "high risk";
   - no "you should stop/start/increase/decrease";
   - no urgency or triage.

   Questions should be open ("What does this result mean for me?", "Is my current dose still right?") rather than leading ("Is my kidney failing?"). This keeps the output inside the FDA "communicate to HCP / organize records" categories and away from the SFDA "interpret" trigger.
4. **Limit anxiety-inducing content.** Avoid cancer, mortality and prognosis framing. For sensitive domains (oncology, mental health, pregnancy, HIV), use fixed templates or skip them. Use neutral tone and plain language at about a 6th–8th grade reading level. I found no specific study on anxiety from AI-suggested questions (see Gaps).
5. **Patient approval as human-in-the-loop.** The patient approves, edits or deletes each question before the PDF is shared. This addresses autonomy, but it is not clinical review and must not be described as one. Chen et al. support oversight. A patient is not a clinician, so wording constraints matter more than approval.
6. **Label it as AI.** Print on the PDF: "Suggested by AI from your records. Not medical advice. Your doctor will interpret your results." Add how to reach a clinician, in line with AB 3030. Show the date each source fact came from.
7. **Fallbacks.** If the LLM fails, times out, or more than N questions fail checks, use deterministic template questions (for example, one per out-of-range lab or new medicine), or print no AI section. Never print unverified output.
8. **Monitoring.** Log inputs, outputs and rejections without unnecessary identifiers. Sample outputs for clinician review. Track rejection rates. This matches FDA DHAC and SFDA emphasis on postmarket monitoring.
9. **Prompt-injection hygiene.** Record text (for example, free-text notes) is untrusted input to the model. Strip instructions from it and keep the fact-list format.

### Gaps
- I found no peer-reviewed study that specifically evaluates LLM-generated "questions to ask your doctor" for safety or patient anxiety.
- I found no study measuring patient automation bias toward AI-suggested questions. The evidence above is about clinicians and message drafts.
- I did not retrieve the npj Digital Medicine safety benchmark (accepted Dec 2025) in detail.

## Q6. Precedents: products with LLM-suggested doctor questions or pre-visit summaries

### Takeaway
Epic's **Emmie** in MyChart is the closest live precedent. Health systems describe it as helping patients "prepare questions to discuss with your doctor" and review medicines before visits. Rollouts went live in 2025–2026, the assistant reads only information already visible to the patient, and it is framed as "not a replacement" for the care team. It runs inside provider portals (HIPAA-covered), not a consumer app. Other named vendors (Apple, Google, Ada, K Health, Abridge, Hippocratic AI, Nabla) were not verified in this research.

### Cited Findings
- **What Emmie does.** Helps patients review medications and allergies and "prepare questions to discuss with your doctor". Can draw on recent visit notes, lab results and past messages. — [Epic: Emmie for Patients](https://www.epic.com/software/emmie/); [TriHealth](https://www.trihealth.com/patients-and-visitors/patient-information/patient-portal-mychart/emmie)
- **Data limits.** Community Health Network (launched 28 Jul 2026) says Emmie only accesses information already visible to the patient in MyChart. — [Community Health Network](https://www.ecommunity.com/news/2026/community-health-network-launches-emmie-ai-powered-assistant-mychart); [Becker's](https://www.beckershospitalreview.com/healthcare-information-technology/ehrs/community-health-network-launches-epics-emmie-in-mychart/)
- **Rollout and framing.** Reid Health calls it a preview feature (patients opt in through a Preview Features toggle) that is "designed to support you, not replace conversations with your doctor or care team". TriHealth says to contact your provider directly for health decisions. — [Reid Health](https://reidhealth.org/Patient-Resources/MyReid-Patient-Portal/Ask-Emmie); [TriHealth](https://www.trihealth.com/patients-and-visitors/patient-information/patient-portal-mychart/emmie)
- **Epic's other AI work.** Epic announced AI agents and new models at its Aug 2025 user meeting. — [Healthcare IT News](https://www.healthcareitnews.com/news/epic-unveils-ai-agents-showcases-new-foundational-models); [Advisory Board](https://www.advisory.com/daily-briefing/2025/08/28/epic-meeting)

### Inferences
- **Industry norms the team should copy:** read-only grounding in the patient's own visible record; opt-in or preview labeling; "supports, does not replace your doctor" framing; and pointing to the provider for decisions.
- **Key difference.** Emmie runs under a covered entity (HIPAA, a provider-chosen vendor). A consumer app carries the FTC HBNR / MHMDA burden itself and has no clinician deploying it, which makes conservative wording more important.
- **No regulatory signal yet.** I found no public evidence of FDA or SFDA action against any "suggested questions" feature.

### Gaps
- I found no verified current information, labeling or limits for Apple, Google, Ada, K Health, Abridge (patient-facing visit summaries), Hippocratic AI or Nabla. These were not researched within the tool budget, so I make no claims about them.
- I found no independent evaluation of Emmie's question-suggestion quality. The sources are vendor or health-system marketing.
