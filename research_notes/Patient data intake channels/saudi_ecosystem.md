# Saudi Arabian Digital Health Ecosystem as Sources of Patient Medical Records (as of Dec 2026)

Research scope: Saudi sources a private consumer medical-records AI app could use to get a patient's records. Method: about 20 web searches and fetches on 2026-12-09. Many official Saudi portals (moh.gov.sa service cards, nphies.sa) render content with JavaScript or return little to automated fetchers, so several answers rest on secondary sources. Those are flagged.

---

## 1. Sehhaty (صحتي): records patients see, export/share, third-party integration

### Takeaway
Sehhaty is the MOH's national patient app. It shows sick leaves and medical reports, Wasfaty prescriptions, vaccinations, and (per secondary sources) lab results and visit history. Patients can view, share or print sick leaves and reports through the phone's share sheet, so a PDF could be produced by printing to PDF. **I found no public third-party API, developer program or patient-authorised data-sharing (FHIR/SMART) program for Sehhaty.** The only realistic intake path today is the patient manually exporting or sharing documents, or taking screenshots.

### Cited Findings
- The MOH lists "reviewing sick leaves and medical reports" as an official Sehhaty e-service. — [my.gov.sa service directory](https://www.my.gov.sa/wps/portal/snp/servicesDirectory/servicedetails/!ut/p/z1/lZFLT8JAEMc_CweOzczSfXGsQpBNtJKGQvdCto_oGttC2RT59q56IIQIOrdJ_o_Jb0DDGnRjevtinG0b8-73TPONepaUREhiSQjHxf1YTp6ICnGGkIIGvS1sCZmRjEsWlkFpRB5QQUUwrlgZ5LmQ3JhRIfnoS100buteIasL6zamG-K-6npbVPvSdlXh2u44RCI4o7A6b49DdufbH0UcJSlBZKCvH_fjx18mwlv-zPvFSYBT71ok86mcJFSlSw6r3lYHWDZtV3tYyT9ZPCCoWyf4B9i33U5HnlvbuOrDwfov4PR5cDxT1AeT5YipFJGyC8El22_BFXjbupbh0QaZ6g_HEO08Ggw-AVcaxw0!/dz/d5/L2dBISEvZ0FBIS9nQSEh/); [MOH Sehhaty platform page](https://www.moh.gov.sa/en/eservices/sehhaty/pages/default.aspx)
- MOH service card "Medical Reports / Sick Leaves" exists, but its details load dynamically and could not be fetched. — [MOH service card](https://www.moh.gov.sa/en/eservices/cards/pages/medical-reports-sick-leaves.aspx)
- Path in the app: log in with Nafath, go to My Profile → Reports & Documents → Medical Reports. Sick leaves and medical reports are described as "verified" and recognised by government and educational authorities, and can be downloaded. — secondary/app-mirror sources: [mwm.ai Sehhaty listing](https://mwm.ai/apps/sehhaty/1459266578); [APKMirror Sehhaty](https://www.apkmirror.com/apk/lean-business-services/sehhaty/sehhaty-%D8%B5%D8%AD%D8%AA%D9%8A-2-19-4-release/)
- A sick leave appears in the Medical Reports section only after a physician issues it. Users can view, share or print it, and third-party guides suggest share-to-email/files or print-to-PDF to get a PDF. — [qiwadesk guide (secondary)](https://www.qiwadesk.com/sick-leave-saudi-arabia/); [ksabuddy guide (secondary)](https://ksabuddy.com/sehhaty-app-guide/); [wathim guide (secondary)](https://www.wathim.com/portals/sehhaty)
- Sick leave status can also be verified on the Seha platform. — [oai.sa "check sick leave on Seha"](https://oai.sa/dalni/en/topics/health/check-sick-leave-seha)
- The MOH states sick leave is issued only after a medical assessment and can be viewed in Sehhaty. — [ksa.com](https://www.ksa.com/health/saudi-health-ministry-sick-leave-medical-assessment/)
- Sehhaty release notes list "Add prescriptions from Wasfaty system", so Wasfaty e-prescriptions appear in Sehhaty. — [mwm.ai Sehhaty listing](https://mwm.ai/apps/sehhaty/1459266578)
- Third-party guides describe Sehhaty as giving a unified view of visits, diagnoses, prescriptions and lab results. Lab results appear only after the facility releases them. — [ksabuddy (secondary)](https://ksabuddy.com/sehhaty-app-guide/); [APKMirror (secondary)](https://www.apkmirror.com/apk/lean-business-services/sehhaty/sehhaty-%D8%B5%D8%AD%D8%AA%D9%8A-2-19-4-release/)
- Seha Virtual Hospital services are accessed through the Sehhaty app. — [Lucidity Insights (secondary)](https://lucidityinsights.com/articles/seha-virtual-hospital-sehhaty-app)
- The app publisher on stores is "Lean Business Services" (the MOH's technology partner). — [APKMirror](https://www.apkmirror.com/apk/lean-business-services/sehhaty/sehhaty-%D8%B5%D8%AD%D8%AA%D9%8A-2-19-4-release/)

### Inferences
- Sick leaves and medical reports are the most reliably exportable Sehhaty artifacts, through share or print-to-PDF. Lab results look view-only in the app. I found no confirmed PDF export for lab results, so they may need screenshots or OCR intake.
- Sehhaty is a government app run by the MOH and Lean. Any data-access deal would need MOH approval and probably NHIC/SDAIA data governance. No public channel exists, so this would be a strategic partnership, not a self-serve API.

### Gaps
- Not verified: whether Sehhaty covers private-sector lab results and visits (as opposed to MOH facilities only), and how complete its vaccination and lab history is.
- Not found: any official MOH statement on a Sehhaty developer/API program, SMART-on-FHIR, or a consent-based "share my record with an app" feature. **Do not assume one exists.**
- Not verified: whether Sehhaty exports structured data (FHIR/JSON/QR) as opposed to PDF only.

---

## 2. NPHIES (CCHI insurance platform, FHIR R4): data flows, who can connect, consumer access

### Takeaway
NPHIES is a FHIR R4 (4.0.1) clearinghouse for **financial and administrative** transactions between licensed providers (HCPs), insurers (HICs) and TPAs. It uses mutually authenticated x.509 messaging. It covers eligibility, prior authorization, claims and payment reconciliation, and claims carry a mandatory minimum data set (diagnoses, procedures, medications). **There is no documented consumer or patient app access.** A startup cannot connect unless it is a licensed provider, payer or TPA, or a certified vendor building for one.

### Cited Findings
- The NPHIES Healthcare Financial Services IG (package nphies-fs 1.0.0, generated 2025-12-03) is based on FHIR R4 4.0.1. It enables exchange between Healthcare Provider organizations and Health Insurer organizations through the central "single point of contact" nphies clearinghouse, and TPAs are participants. — [portal.nphies.sa IG](https://portal.nphies.sa/ig/reading-this-guide.html)
- Use cases: eligibility, prior/advanced authorization, claims and batch claims, payment reconciliation and notice, information request and submission, cancellation, polling and status. Exchange uses mutually authenticated FHIR messaging with x.509 certificates. The IG describes no patient or consumer access. — [portal.nphies.sa IG](https://portal.nphies.sa/ig/reading-this-guide.html)
- Messages are FHIR bundles with a MessageHeader, sent to the $process-message operation. Saudi-specific profiles and code systems are required. — [Bonami Software NPHIES checklist (vendor)](https://www.bonamisoftware.com/blog-nphies-checklist); [Bonami NPHIES integration (vendor)](https://www.bonamisoftware.com/nphies-integration)
- NPHIES was introduced by CCHI and NHIC. Its claims carry a mandatory Minimum Data Set (patient-level diagnoses, procedures, medications, claim values). Its "clinical services" are intended to support a Unified Digital Health Record, "a centralized platform that encompasses all patient data". — [Saudi Journal of Health Systems editorial, Karger, Dec 2024](https://karger.com/sjh/article/doi/10.1159/000542561/917352/Unveiling-the-National-Platform-for-Health-and)
- Hospitals such as King Abdullah Medical City Makkah cite NPHIES interoperability as part of EHR upgrades. — [Intelligent CIO, Dec 2024](https://www.intelligentcio.com/me/2024/12/23/king-abdullah-medical-city-makkah-upgrades-emr-to-trakcare-unified-health-information-system/)
- HL7 Saudi Arabia describes NPHIES as the platform for the unified digital health record. — [HL7 Saudi Arabia presentation to HL7 Intl, Sept 2022](https://confluence.hl7.org/download/attachments/139661240/18-9-2022%20HL7%20Saudi%20Arabia%20Pres%20to%20HL7%20Int.%20v6.0.pdf?version=1&modificationDate=1663849873512&api=v2)

### Inferences
- NPHIES holds rich claims-derived data (diagnoses, procedures, medications for insured, mostly private-sector patients). It is closed to consumer apps, and approval would sit with CCHI (now commonly styled the Council of Health Insurance, CHI). The realistic startup role is as a vendor to a licensed provider or payer, not direct patient-side access.
- The NPHIES SBS/ICD/Saudi code systems matter to a records app as **vocabularies for normalising extracted data** even without API access.

### Gaps
- Not found: official onboarding requirements (certification test suite, fees, timeline) for new NPHIES participants. The portal content was not retrievable beyond the IG.
- Not verified: the current status of NPHIES's clinical/"Unified Digital Health Record" exchange (e.g. a separate clinical IG), and whether any patient-facing access exists.
- Not verified: SBS (Saudi Billing System) code-set details and licensing.

---

## 3. NHIC / Saudi Health Information Exchange (SeHE), unified EHR, standards, patient-access/consent program

### Takeaway
NHIC (National Health Information Center, under the Saudi Health Council) publishes the Saudi eHealth interoperability standards and SeHE policies. These cover patient and provider identification, coded lab results and orders, clinical notes and summaries, immunization and eReferral, with testing and certification of HIE "nodes". They are aimed at **licensed healthcare facilities and their systems**, not consumer apps. Sharing in SeHE requires a Health ID. The national goal is a whole-population digital record by 2030. **I found no national patient-access API or consumer consent program.**

### Cited Findings
- NHIC/SeHE policies define SeHE as delivering capabilities for electronic sharing of health information across KSA. Specs cover "all KSA approved healthcare facilities": MOH facilities, PHCs, medical cities, and government and private hospitals. A health record cannot be shared in SeHE without a permanent or temporary Health ID. — [NHIC IS0303 SeHE Policies v1.0 (via DataGuidance)](https://www.dataguidance.com/sites/default/files/is0303_saudi_health_information_exchange_policies_v1.0.pdf)
- Systems become HIE nodes only after testing and certification. — [NHIC IS0304 SeHE Testing & Certification Policies](https://nhic.gov.sa/standards/Policies/IS0304-Saudi-Health-Information-Exchange-Testing-and-Certification-Policies-v1.0.pdf)
- Published NHIC standards include: coded lab results sharing (IS0003), coded lab orders (IS0004), clinical notes and summaries (IS0007), eReferral/eTransfer (IS0011), immunization use case (UC0009), patient identification (UC0001) and provider identification (UC0002). — [IS0003](https://nhic.gov.sa/standards/lab/IS0003-Saudi-eHealth-Core-IS-for-Sharing-Coded-Lab-Results-v1.0.pdf); [IS0004](https://nhic.gov.sa/standards/lab/IS0004-Saudi-eHealth-Core-IS-for-Coded-Lab-Orders-v1.0.pdf); [IS0007](https://nhic.gov.sa/standards/Clinical-Notes-and-Summaries/IS0007-20Saudi-20eHealth-20Core-20IS-20for-20Clinical-Notes-and-Summaries-20IS-20v1.0.pdf); [IS0011](https://nhic.gov.sa/standards/eReferral-and-eTransfer/IS0011-Saudi-eHealth-Core-IS-for-eReferral-and-eTransfer-Workflow-v1.0.pdf); [UC0009](https://nhic.gov.sa/standards/Immunization/UC0009-Saudi-eHealth-Immunization-Use-Case-v1.0.pdf); [UC0001](https://nhic.gov.sa/standards/Admin-Patient-Identification/UC0001-Saudi-eHealth-Patient-Identification-Interoperability-Use-Case-v1.0.pdf); [UC0002](https://nhic.gov.sa/standards/Admin-Provider-Identification/UC0002-Saudi-eHealth-Provider-Identification-Interoperability-Use-Case-v1.0.pdf)
- Caveat: these NHIC v1.0 standards date from about 2016 (search index age about 3,884 days) and predate the NPHIES FHIR rollout. — same sources above
- The sector targets a digital medical record covering the entire population by 2030. — [Oxford Business Group, Saudi Arabia 2025](https://oxfordbusinessgroup.com/reports/saudi-arabia/2025-report/health-life-sciences/system-overhaul-regulatory-reform-and-institutional-restructuring-underpin-sector-transformation-and-growth-overview/)
- The government allocated SAR 4 billion (about USD 1.07bn) to the National EHR effort. MOH is prioritising EHR implementation in all primary healthcare centres. — [Frontiers in Medicine 2025](https://www.frontiersin.org/journals/medicine/articles/10.3389/fmed.2025.1502184/full)
- The Health Sector Transformation Program includes health clusters and unified EHRs. — [US-Saudi Business Council, Saudi Healthcare Sector 2025 (Dec 2024)](https://www.ussaudi.org/wp-content/uploads/2025/01/Saudi-Healthcare-Sector-2025.pdf)
- A secondary source cites a 2026–2027 goal to link unified EHRs across all regional health clusters. — [Leaders MENA (secondary)](https://www.leaders-mena.com/beyond-hospital-beds-how-saudi-arabia-uses-ai-to-anticipate-health-risks/)
- Global Health Saudi (promotional) claims 15M patients covered and a 100% coverage target by 2025. Unverified. — [Global Health Saudi blog](https://www.globalhealthsaudi.com/news/blogs/saudi-arabia-digital-healthcare-system/)

### Inferences
- "Riayati" is not confirmed by my sources as the SeHE name. The national exchange is documented as **SeHE**, with NPHIES increasingly described as the vehicle for the unified record. Treat naming as uncertain.
- The NHIC coded-lab and clinical-summary standards are useful target schemas for the app's internal data model. They tell you what Saudi lab and clinical-note data should look like.
- Approval for any HIE/unified-record access would involve NHIC (standards and certification), MOH (operator), and SDAIA (PDPL regulator). In practice this is a multi-year government partnership, not a startup-scale path.

### Gaps
- Not found: an official current (2025–2026) count of facilities connected to SeHE or NPHIES clinical exchange.
- Not found: Saudi FHIR "core" clinical profiles beyond the NPHIES financial IG, or a national patient-access/consent API (US-style "Patient Access API").
- Not verified: whether NHIC has been reorganised or renamed (e.g. folded into the Saudi Health Council or Health Holding) by 2026.

---

## 4. Wasfaty, Seha Virtual Hospital, Anat, Tawakkalna, Mawid: data held and accessibility

### Takeaway
These are MOH-ecosystem services. Wasfaty prescriptions flow into Sehhaty. Seha Virtual Hospital is accessed via Sehhaty. Mawid (appointments) has been absorbed into Sehhaty. None has a documented public third-party API. Evidence on Anat (أناة) and Tawakkalna health data was not found in this research round.

### Cited Findings
- Wasfaty e-prescriptions can be added to and viewed in Sehhaty. — [mwm.ai Sehhaty listing](https://mwm.ai/apps/sehhaty/1459266578)
- Wasfaty has reportedly processed 40M+ prescriptions for 14M+ people (secondary source, undated). — [search-result summary of secondary source; see Sehhaty app listings](https://mwm.ai/apps/sehhaty/1459266578)
- Seha Virtual Hospital is tied to the Sehhaty app. The MOH sandbox was launched at the "Virtual Hospital and Innovation Enablement Center" in Riyadh (Dec 2022). — [Lucidity Insights](https://lucidityinsights.com/articles/seha-virtual-hospital-sehhaty-app); [SPA announcement](https://www.spa.gov.sa/N2157121)

### Inferences
- For a records app, Wasfaty data is best obtained through Sehhaty (patient view) or the pharmacy's dispensing slip. There is no independent consumer channel.

### Gaps
- **Anat (أناة)**: no sources found. Its purpose and data holdings are unverified.
- **Tawakkalna**: no sources found on current (2026) health data (historically COVID vaccination status and health passport). API access is unverified.
- **Mawid**: no source confirming its current status. It is commonly reported as merged into Sehhaty, but I did not verify this.
- The Wasfaty statistic is from a weak secondary source.

---

## 5. Sandbox / innovation programs and SFDA SaMD rules relevant to a records AI app

### Takeaway
The MOH runs a **Healthcare Regulatory Sandbox (البيئة الحاضنة التنظيمية للرعاية الصحية)** for digital health and AI. It launched in Dec 2022 and has supported 342 solutions, 25 of which went to implementation (2026 report). It requires an MVP and IP ownership, and incubation lasts 3–6 months after roughly 4–5 weeks of acceptance. It is the most realistic structured entry point for a startup. The SFDA regulates AI/ML medical devices through MDS-G010 (Nov 2022) and a digital health products guidance (reported as MDS-G27, Aug 2025). A records app that only stores and displays data is likely outside SaMD. Features that interpret results, flag abnormalities or give clinical recommendations may trigger SFDA Medical Device Marketing Authorization (MDMA). Health data is "sensitive data" under the PDPL, which SDAIA enforces.

### Cited Findings
- MOH Healthcare Regulatory Sandbox: an official government service listing. — [my.gov.sa service 266578](https://my.gov.sa/ar/services/266578); [eParticipation sandbox initiative](https://eparticipation.my.gov.sa/co-creation/initiatives/sandbox/)
- The MOH invited individuals and companies to participate. The sandbox was launched in Dec 2022 at the Virtual Hospital and Innovation Enablement Center and received 120+ solutions early on. — [SPA](https://www.spa.gov.sa/N2157121); [Sabq](https://sabq.org/article/ACJg6JN); [Ghran News](https://ghrannews.com/305588/)
- Process: initial acceptance within 10 working days, final acceptance within 10 more working days, incubation starting within 5 days and lasting 3–6 months. Requirements: a complete MVP, a fit with targeted trial areas, and ownership of or authorisation for the solution (patent/IP proof). The 2024 call closed 31 Aug 2024. — [Newspens](https://newspens.sa/post/48617); [my.gov.sa](https://my.gov.sa/ar/services/266578)
- A July 2026 report says the sandbox supported 342 innovative solutions, 25 of which were developed for implementation. — [MENA Wire Now (Arabic), Jul 2026](https://ar.menawirenow.com/2026/07/health-ministry-supports-innovative-solutions-through-sandbox-initiative/)
- A service fee of SAR 520 is listed by one aggregator but not in official announcements (unverified). — [saudia.services](https://saudia.services/service/545/%D8%A7%D9%84%D8%A8%D9%8A%D8%A6%D8%A9-%D8%A7%D9%84%D8%AD%D8%A7%D8%B6%D9%86%D8%A9-%D8%A7%D9%84%D8%AA%D9%86%D8%B8%D9%8A%D9%85%D9%8A%D8%A9-%D9%84%D9%84%D8%B1%D8%B9%D8%A7%D9%8A%D8%A9-%D8%A7%D9%84%D8%B5%D8%AD%D9%8A%D8%A9)
- SFDA MDS-G010 (v1.0, 29 Nov 2022) sets the requirements for MDMA for AI/ML-based medical devices that diagnose, manage or predict disease by analysing medical data. Whether it is binding is disputed (soft law versus functionally binding). — [PMC: Regulating AI-Based Medical Devices in Saudi Arabia](https://pmc.ncbi.nlm.nih.gov/articles/PMC11250741/); [Trinka blog](https://www.trinka.ai/blog/saudi-arabias-ai-healthcare-rules-arent-soft-law-in-any-way-that-matters/)
- One 2026 source cites "MDS-G27 Guidance on Digital Health Products v1.0 (11 Aug 2025)" as determining which software, apps, decision support and scribes qualify as medical devices. Other sources cite different numbering (e.g. MDS-G23). — [meddeviceguide (secondary)](https://meddeviceguide.com/blog/digital-health-ai-medical-device-regulation-mena-sfda-ede-titck-guide); [surgy.health (secondary)](https://surgy.health/blog/ai-in-healthcare-uae-saudi-arabia)
- PDPL: SDAIA enforces it, and health data is treated as sensitive, needing explicit consent and heightened safeguards. MOH, the Saudi Health Council and CHI may impose their own health-data rules. SDAIA issued data-transfer-abroad regulations in Aug–Sep 2024. — [CMS expert guide](https://cms.law/en/int/expert-guides/cms-expert-guide-to-data-protection-and-cyber-security-laws/saudi-arabia); [Chambers Data Protection 2026 – KSA](https://chambers.com/practice-guides/guides/data-protection-privacy-2026/saudi-arabia/law-and-practice); [Bird & Bird 2025 (summary only, page paywalled)](https://twobirds.com/en/insights/2025/saudi-arabia-health-data-under-the-personal-data-protection-law); [Kiteworks (vendor)](https://www.kiteworks.com/regulatory-compliance/pdpl-compliance-saudi-healthcare-data-protection/)
- Healthcare providers are typically data controllers even where AI or cloud tools come from third parties. Processing agreements should cover sub-processing and audit. — [Al Tamimi](https://www.tamimi.com/law-update/the-healthcare-issue/articles/cloud-ai-and-healthcare-outsourcing-in-saudi-arabia-building-regulatory-readiness/)

### Inferences
- A consumer app where the patient uploads their own documents makes the startup the controller under the PDPL. It needs explicit consent, a privacy notice and SDAIA registration where applicable, and Saudi data residency or transfer-compliance should be expected, especially for cloud LLM processing outside KSA.
- A realistic startup timeline: launch as a non-SaMD "personal record organiser" (patient uploads PDFs or photos) within months. Apply to the MOH sandbox when a call is open, which takes about 1–2 months to acceptance plus 3–6 months of incubation. That is the route toward any MOH data partnership. AI interpretation features need an SFDA classification assessment first.

### Gaps
- Not verified: whether a 2025–2026 MOH sandbox call is currently open. Not checked: whether SDAIA or the Saudi Central Bank-style "sandbox" programs cover health data. Health Holding Co. innovation programs were not researched.
- SFDA guidance numbers and dates (MDS-G23/G27) should be checked on sfda.gov.sa directly.
- Not found: a PDPL health-sector implementing rule text, or an NHIC data-sharing regulation.

---

## 6. EHR systems at major Saudi hospital groups, and patient app/portal export/API

### Takeaway
Confirmed: **KFSH&RC on Cerner Millennium (now Oracle Health) since 2002**, **NGHA on BESTCare** (Korean-origin, ezCaretech/SNUH lineage, unified 2016, HIMSS 7 in 2019), and **KFMC on Epic (Feb 2021)**. Several government and university hospitals and IMC Jeddah run **InterSystems TrakCare**. I could not verify the EHRs at HMG (Sulaiman Al Habib), Fakeeh, Saudi German, Mouwasat, Dallah or Almana from public sources. The HMG app shows lab, radiology, prescriptions and sick leave, but PDF export is unconfirmed. **No private group publishes a patient-facing third-party API.**

### Cited Findings
- KFSH&RC has been a Cerner Millennium client since 2002. It reached HIMSS Ambulatory Stage 7 in 2015 (first outside North America), crediting its patient portal "Sehaty" (a different product from the MOH's Sehhaty). — [Cerner press release](https://cernercorporation.gcs-web.com/news-releases/news-release-details/king-faisal-specialist-hospital-research-centre-achieves-highest); [Zawya](https://www.zawya.com/en/press-release/king-faisal-specialist-hospital-amp-research-centre-achieves-highest-level-of-health-care-it-adoption-ryke92ij)
- The KFSH&RC Jeddah Family Medicine Clinic reached O-EMRAM Stage 7 in 2018. KFSH&RC received the first HIMSS Davies Award in KSA (around 2020). — [HIMSS Analytics](https://www.himssanalytics.org/asia-pacific/king-faisal-stage-7); [Cerner blog](https://www.cerner.com/ae/blog/2020/02/02/06/17/king-faisal-specialist-hospital-and-research-centre---first-recipient-of-himss-davies-award-in-ksa)
- KFSH&RC collaborated with Oracle Cerner on a transplant workflow and has MoUs with Oracle Health on AI/data. One is non-binding and links clinical, genetic and research data. — [Oracle Cerner ME blog](https://www.cerner.com/ae/en/blog/multiple-expansions-go-lives-and-awards-for-oracle-cerner-clients-in-middle-east-africa); [tai.news](https://tai.news/kfsh-oracle-health-eye-ai-deal-to-reshape-saudi-healthcare/)
- NGHA runs BESTCare, a unified EMR implemented in 2016 and initially bought from a South Korean company (2014). It covers 5 tertiary centres (Riyadh, Jeddah, Dammam, Madinah, Taif) plus 16 primary and secondary facilities, and was recognised as HIMSS Stage 7 in 2019. — [Frontiers in Epidemiology 2025](https://www.frontiersin.org/journals/epidemiology/articles/10.3389/fepid.2025.1742715/full); [Edinburgh thesis](https://era.ed.ac.uk/server/api/core/bitstreams/b23be851-2863-4e9b-a40e-0caf4126a488/content); [Wikipedia MNGHA](https://en.wikipedia.org/wiki/Ministry_of_National_Guard_Health_Affairs)
- King Fahad Medical City (MOH, Riyadh) introduced Epic in Feb 2021. — [Wikipedia KFMC (via search)](https://en.wikipedia.org/wiki/King_Fahad_Medical_City)
- InterSystems TrakCare sites: IMC Jeddah (private; cloud-based EMR), KAAUH Riyadh, KAMC Makkah (with NPHIES interoperability, Dec 2024), and King's College Hospital Jeddah (TrakCare, and first in EMEA for IntelliCare). — [Healthcare IT News IMC](https://www.healthcareitnews.com/news/emea/saudi-arabias-imc-adopt-intersystems-trakcare); [Zawya KAAUH](https://www.zawya.com/en/press-release/companies-news/kaauh-enhances-patient-centered-care-and-streamlines-clinical-workflows-with-intersystems-360386); [Intelligent CIO KAMC](https://www.intelligentcio.com/me/2024/12/23/king-abdullah-medical-city-makkah-upgrades-emr-to-trakcare-unified-health-information-system/); [DH Arab KCH Jeddah](https://dharab.com/kings-college-hospital-jeddah-to-become-first-hospital-in-emea-to-run-intersystems-intellicare/)
- The Dr. Sulaiman Al Habib (HMG) patient app lists lab results, radiology reports and images, prescriptions and sick-leave reports "the moment they are ready". A redesigned "Beta" app exists (App Store id6758851027). PDF download was not confirmed in the listings. A separate "HMG Doctor" app is for clinicians. — [App Store HMG](https://apps.apple.com/app/id733503978); [App Store HMG Beta](https://apps.apple.com/us/app/id6758851027); [HMG Doctor](https://apps.apple.com/sa/app/id935273167)
- KAAUH has a patient app ("KAAUH Patient"). — [App Store](https://apps.apple.com/us/app/kaauh-patient/id1502802835)

### Inferences
- In principle the Cerner/Oracle Health (KFSH&RC), Epic (KFMC) and TrakCare sites have vendor FHIR capability. In the US, Epic and Oracle expose patient-facing FHIR because regulation requires it. **No Saudi rule I found mandates this, and I found no evidence these Saudi deployments expose patient-facing FHIR endpoints to third-party apps.** Treat this as unavailable until confirmed with each hospital.
- HMG is widely reported in the industry to run its own in-house HIS. I could not source this, so treat it as unverified.

### Gaps
- EHR vendor unverified for: Dr. Soliman Fakeeh, Saudi German Hospitals, Mouwasat, Dallah, Almana, and HMG. Annual reports or prospectuses should be checked (the Fakeeh IPO research PDF on Argaam may mention it: [Argaam Fakeeh report](https://argaamplus.s3.amazonaws.com/4066461e-1c91-4c3c-b842-0dbf8765da7f.pdf), not reviewed).
- Not verified: the vendor behind MOH health clusters' unified EHR (Oracle/Cerner involvement was not confirmed).
- Not verified: whether any hospital portal allows PDF download (only app-store feature lists were found).

---

## 7. Lab chains: how patients receive results; partner APIs

### Takeaway
The Saudi lab chains Al Borg and Delta deliver results through their own apps and websites. A Delta customer review mentions WhatsApp delivery. **Al Mokhtabar is Egyptian**, so check whether it operates in KSA. No public partner APIs were found for any chain. Unilabs was not researched successfully.

### Cited Findings
- Al Borg Medical Laboratories' app (Google Play) lets patients get test results directly in the app and request home visits. — [Google Play Al Borg](https://play.google.com/store/apps/details?id=com.alabdelaziz.alborglaboratories_testlist&amp%3Bhl=en_US&amp%3Bgl=US)
- Delta Labs (Saudi) website: book tests, track results, and compare previous and current results. A customer review says results arrived within 24 hours via WhatsApp. — [Delta Labs](https://delta-medlab.com/en/); [Delta About Us](https://delta-medlab.com/en/about-us/); [Delta Labs app](https://play.google.com/store/apps/details?id=com.delta.examination)
- Al Mokhtabar's site describes it as Egypt's CAP-accredited lab. Its app offers result viewing and online payment. — [Al Mokhtabar](https://almokhtabar.com/en/)

### Inferences
- Lab-chain results most likely reach patients as PDFs through the app, an SMS link or WhatsApp. Supporting PDF and image upload plus WhatsApp-forwarded PDFs is the pragmatic intake method.

### Gaps
- No official confirmation of SMS-link or WhatsApp PDF delivery policies at any chain. No partner/API programs found. Unilabs KSA not covered. Not verified whether lab-chain results also flow into Sehhaty or NPHIES (lab claims would flow to NPHIES for insured patients).

---

## 8. Practical: how Saudi patients typically get their reports today

### Takeaway
Patients get records through a mix of channels: the MOH Sehhaty app (sick leaves, medical reports, Wasfaty prescriptions, some labs); each hospital group's own app (e.g. HMG app for lab, radiology, prescriptions and sick leave); lab-chain apps and WhatsApp; and paper printouts or CDs for radiology. No single consumer-accessible aggregated record or API exists. The pragmatic MVP intake is **patient-uploaded PDFs, screenshots and photos, plus share-sheet/WhatsApp forwarding**, with Saudi code systems (NPHIES/SBS, NHIC lab coding) used for normalisation.

### Cited Findings
- Sehhaty reports and sick leaves can be shared or printed (print-to-PDF). — [qiwadesk](https://www.qiwadesk.com/sick-leave-saudi-arabia/); [ksabuddy](https://ksabuddy.com/sehhaty-app-guide/)
- The HMG app provides lab, radiology, prescription and sick-leave reports. — [App Store HMG](https://apps.apple.com/app/id733503978)
- Lab results are delivered via lab apps, with WhatsApp reported for Delta. — [Delta About Us](https://delta-medlab.com/en/about-us/); [Al Borg Google Play](https://play.google.com/store/apps/details?id=com.alabdelaziz.alborglaboratories_testlist&amp%3Bhl=en_US&amp%3Bgl=US)
- There is a national plan for a whole-population digital record by 2030, which is not yet consumer-exposed. — [Oxford Business Group](https://oxfordbusinessgroup.com/reports/saudi-arabia/2025-report/health-life-sciences/system-overhaul-regulatory-reform-and-institutional-restructuring-underpin-sector-transformation-and-growth-overview/)

### Inferences
- Approval map for a startup:
  - Patient-upload model: SDAIA/PDPL compliance only, plus an SFDA check if AI interprets results.
  - Hospital integration: bilateral agreement with each hospital, which is the data controller, plus the hospital's IT/vendor.
  - Sehhaty/MOH data: MOH partnership, likely via the sandbox.
  - NPHIES: CHI. Not open to consumer apps.
  - SeHE/NHIC: NHIC certification, for facilities only.
- Realistic timeline: patient-upload MVP in 0–6 months. MOH sandbox in about 6–9 months from an open call. Hospital-by-hospital integrations in 6–18 months each with no guarantee. National exchange access is not realistic in the near term.

### Gaps
- No survey data found quantifying how Saudi patients receive reports (paper vs app vs WhatsApp). The channel mix above is pieced together from individual sources, not measured.
