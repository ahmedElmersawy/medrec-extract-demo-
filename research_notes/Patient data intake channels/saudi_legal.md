# Saudi Arabia: legal and regulatory requirements for a private consumer app that takes in, stores and AI-processes patients' medical records (as of Dec 2026)

> **NOT LEGAL ADVICE.** These are research notes compiled 2026-12-09 from web sources. Many are secondary sources (vendor blogs, law-firm summaries). Several official PDFs (SFDA MDS-G027, NCA ECC/CCC) could not be fully parsed in this session. Article numbers marked "(unverified)" come from background knowledge, not from a source fetched in this session. A Saudi-qualified lawyer must review all of this before launch.

## Q1. PDPL and Implementing Regulations: health data as sensitive data, legal basis and consent, notice, DPO, records, breach, registration, penalties

### Takeaway
Health data is "sensitive data" under the PDPL. The law has been fully enforceable since 14 Sep 2024, and SDAIA is now actively enforcing it: 48 enforcement decisions in 2025, and compliance-verification forms sent to registered controllers from July 2026. A consumer medical-records app is a controller of sensitive data. In practice it needs explicit consent, a privacy notice, a DPO, records of processing, registration on SDAIA's National Data Governance Platform, an impact assessment, and a 72-hour breach process. A draft amendment package (consultation closed 5 Nov 2026) would tighten several of these, including localisation by default.

### Cited Findings
- **Legal instruments.** The PDPL was issued by Royal Decree M/19 (16 Sep 2021) and amended by Royal Decree M/148 (27 Mar 2023). Art. 29 covers cross-border transfers and Art. 3 covers scope. — [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Timeline.** The PDPL came into force 14 Sep 2023 with a one-year grace period, and became fully enforceable 14 Sep 2024. — [Securiti (vendor)](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)
- **Health data is sensitive data.** Art. 1(11) lists racial or ethnic origin; religious, intellectual or political belief; security data; criminal convictions; identifying biometric or genetic data; **health data**; and data showing that one or both parents are unknown. — [King & Spalding fn.4](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law); [recordinglaw.com summary](https://www.recordinglaw.com/world-laws/world-data-privacy-laws/saudi-arabia-data-privacy-laws/)
- **Consent.** The PDPL puts particular emphasis on sensitive data, including health information, and requires explicit consent and strict governance. — [search summary of vendor guides, e.g. cmarix](https://www.cmarix.com/blog/building-hipaa-compliant-telemedicine-apps-for-ksa/). SDAIA's own PDPL guide gives the example of a provider asking for consent before any personal data is collected, shared or used. — [SDAIA Guide to the PDPL v1.0, Dec 2023](https://dgp.sdaia.gov.sa/wps/wcm/connect/85a664fd-6e4e-4edb-bab4-1cbdb02ba6d5/Guide+to+the+saudi+PDP+law+HANDBOOK__%D9%90EN.pdf?MOD=AJPERES&amp=&CONVERT_TO=url&amp=&CACHEID=ROOTWORKSPACE-85a664fd-6e4e-4edb-bab4-1cbdb02ba6d5-oQ7VTRz)
- **Breach notification.** Implementing Regulation Art. 24(1) requires notifying SDAIA within 72 hours of becoming aware of an incident that potentially causes harm to the data or the data subject, or conflicts with their rights. Data subjects must be told without undue delay where harm is likely. Sources differ on numbering: some cite PDPL Art. 20 for the statutory duty and Implementing Regulation Art. 24 for the 72-hour detail. — [search summary of compliance guides, e.g. e-cens, bdemerson](https://www.bdemerson.com/article/saudi-pdpl)
- **Penalties.** Administrative fines go up to SAR 5 million per violation and can be doubled for repeat violations. Disclosing or publishing sensitive data in breach of the law, with intent to harm or for personal benefit, is a crime under **Art. 35**: up to 2 years' imprisonment and/or a fine of up to SAR 3 million. — [bdemerson](https://www.bdemerson.com/article/saudi-pdpl); [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)
- **DPO.** One compliance guide cites a DPO obligation under PDPL **Art. 30**. — [search summary, waqi.ai / arelion.dev](https://arelion.dev/guides/saudi-pdpl-ai/)
- **Registration.** Controllers register on SDAIA's National Data Governance Platform. Overseas organisations can now register too; before, only entities with a Saudi commercial registration could. Eligible foreign controllers include those processing sensitive data or whose core activities involve processing personal data. — [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)
- **Active enforcement.** On 16 Jan 2026 SDAIA announced that its Committees for Reviewing Violations had issued **48 enforcement decisions in 2025**. From **7 Jul 2026** SDAIA began sending a "PDPL Compliance Verification Form" to registered controllers. It asks for evidence on governance, legal basis and consent, vendor and processor contracting and monitoring, retention and destruction, data subject rights, cross-border transfers, incident response and DPO appointment. — [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)
- **Draft amendments (NOT in force).** SDAIA opened a consultation on Istitlaa on 6 Oct 2026, with comments due **5 Nov 2026**. If adopted, the amendments take effect 60 days after Official Gazette publication. Proposed changes:
  - (A) personal data stored in-Kingdom by default, with compliant transfers still allowed;
  - (B) a missed 30-day data-subject-request deadline counts as a refusal, and the data subject can complain directly to SDAIA;
  - (C) notify SDAIA of **any** breach, not only those likely to cause harm;
  - (D) controllers that transfer or disclose data abroad must **register with SDAIA**;
  - (E) 20 business days to answer SDAIA requests;
  - (F) privacy notices in clear, simple language, in the language the service is delivered in.
  - Impact assessment, marketing consent and DPO provisions are also revised. An earlier April 2025 draft was never finalised.
  - Source: [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/); [search summary of King & Spalding / webify](https://www.webify.ai/news/saudi-pdpl-data-residency-draft-ai). Only one source reports the Nov 2026 consultation, so check it on istitlaa.ncc.gov.sa.
- **AI.** SDAIA's AI governance guidance is largely advisory. The PDPL still applies to AI processing personal data, including impact assessments for new technologies and automated decisions. 2026 is the Kingdom's "Year of AI". A Personal Data Protection track in SDAIA's Data Regulatory Sandbox opened 6 Oct 2026 for 2 months via the NDGP. — [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)

### Inferences
- **Article numbers from background knowledge (unverified in this session; check against the SDAIA text):**
  - PDPL Art. 5–6: consent and its exceptions;
  - Art. 10: collection directly from the data subject, with exceptions;
  - Art. 12: privacy policy;
  - Art. 13: notice at collection;
  - Art. 15: disclosure conditions;
  - Art. 19: security measures;
  - Art. 20: breach notification;
  - **Art. 23: health data.** Procedures must restrict access to the minimum number of staff, only as needed to provide health services;
  - Art. 25: marketing;
  - Art. 29: transfers;
  - Art. 30–32: DPO, records and portal registration;
  - Art. 35–36: penalties.
  - The Implementing Regulations reportedly require explicit consent for sensitive-data processing and a DPO where a controller's **core activities involve large-scale processing of sensitive data**. A consumer medical-records app almost certainly meets this. They also require an impact assessment for processing sensitive data or using new technologies.
- **Classification.** The app will be classed as a controller processing sensitive data at scale. Expect DPO + NDGP registration + RoPA + DPIA + 72h breach plan as the baseline. The live SDAIA compliance-verification form makes it likely these will be checked documentarily.
- **Consent design.** Consent for AI processing of medical records should be explicit and specific to each purpose: storage, AI summarisation and transfer abroad, each as separate toggles. It must be withdrawable, recorded with timestamps, and backed by an Arabic privacy notice.

### Gaps
- I did not fetch the official PDPL or Implementing Regulations text, so the exact article numbers for DPO criteria, RoPA content and impact assessment triggers are unverified.
- I could not confirm whether the Oct–Nov 2026 draft amendments have been adopted as of Dec 2026.
- I found no SDAIA public enforcement decision involving a health app.

## Q2. Regulation on Personal Data Transfer outside the Kingdom: does a call to a US LLM API count, and what is needed?

### Takeaway
Yes. Sending medical documents to Anthropic, OpenAI or Google endpoints outside KSA is a "transfer" or "disclosure" outside the Kingdom under PDPL Art. 29 and the Transfer Regulation. It needs a permitted purpose, the additional conditions (or an appropriate safeguard), and a prior risk assessment. Because health data is sensitive, the convenient "direct service to data subject" exemption is **not available**. Saudi SCCs (controller-to-processor module) plus a documented risk assessment are the realistic route. SDAIA still has **no published adequacy list**, so the US has no adequacy status.

### Cited Findings
- **Instruments.**
  - SDAIA issued the revised Regulation on Personal Data Transfer Outside the Kingdom in Aug 2024 (effective 1 Sep 2024): Art. 2 sets out "other purposes" and Art. 7 the risk assessment.
  - SDAIA published the Risk Assessment Guideline in **Feb 2025**. It is described as "not legally binding" and comes with a supporting tool.
  - Sources: [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law); [search summary of Securiti](https://securiti.ai/regulation-on-personal-data-transfer-outside-the-kingdom/)
- **Permitted purposes (PDPL Art. 29(1)).**
  - An obligation under an agreement to which KSA is a party.
  - Serving KSA's interests.
  - An obligation to which the **data subject is a party**.
  - Other purposes in Transfer Regulation Art. 2: necessary central processing, providing a service or benefit to the data subject, and scientific research.
  - Source: [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Additional conditions (all must be met).**
  - (a) No prejudice to national security or KSA's vital interests.
  - (b) Adequate protection at the destination, as assessed by SDAIA.
  - (c) Data minimisation, limited to the minimum necessary.
  - Source: [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Adequacy.** SDAIA has **not published an adequacy list** as of Oct 2026, even though Transfer Regulation Art. 3(1) requires one, reviewed every 4 years. — [search summary (Securiti / King & Spalding)](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)
- **Exempt cases.** These can proceed without conditions (b) or (c), provided an appropriate safeguard is used and a risk assessment is done:
  - (1) Centralised operations within a multinational group: BCRs, Saudi SCCs or a Certificate.
  - (2) Direct service or benefit to the data subject: the importer must hold a Certificate, and **no sensitive data**.
  - (3) Scientific research: SCCs or a Certificate, **no sensitive data**.
  - Source: [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Safeguards.**
  - Saudi SCCs are modular: C2C, C2P, P2P and P2C. Their security appendices are more detailed than the EU SCCs'. They have no docking clause, though the guidelines appear to allow adding one.
  - BCRs are intra-group only and not usable with third-party vendors.
  - Certificates come from approved agencies, with details still limited.
  - SDAIA reviews safeguards every 2 years.
  - Source: [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Risk assessment (Transfer Regulation Art. 7).** It must be done **before** the transfer when relying on a safeguard. It covers purpose, nature and geographic scope, safeguards, the recipient's protection level, and minimisation measures. — [King & Spalding](https://www.kslaw.com/news-and-insights/international-personal-data-transfers-under-saudi-arabias-data-protection-law)
- **Proposed changes.** The draft amendments (Oct 2026 consultation) would add **in-Kingdom storage by default** and **registration with SDAIA for controllers transferring data abroad**. — [Securiti](https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/)

### Inferences
- **An API call is a transfer.** The PDPL treats "transfer or disclosure" outside the Kingdom broadly. Sending a PDF or text of a medical record to a model endpoint in the US or EU, even transiently and with zero data retention, is very likely a transfer. The LLM provider acts as the app's processor (C2P module).
- **Why the transfer is fragile:**
  - The best-fitting permitted purpose is "an obligation to which the data subject is a party", meaning the app's terms of service with the patient.
  - Condition (b) is hard to meet with no adequacy list.
  - The "direct service" exemption is unavailable for sensitive data.
  - So the transfer rests on Saudi SCCs + the Art. 7 risk assessment + minimisation (strip identifiers before sending where possible) + explicit consent.
  - If the draft localisation amendment is adopted, the primary record store must be in-Kingdom, and only minimised payloads may go abroad.
- **Mitigation options.** Pseudonymise and de-identify before calling foreign LLMs, use zero-retention API terms, or use an in-Kingdom model (see Q6). Any of these reduces risk materially.

### Gaps
- I did not verify whether SDAIA has approved any "Certificate" issuers, or whether Anthropic, OpenAI or Google offer Saudi SCCs in their DPAs.
- I found no official SDAIA statement on transient LLM inference as a transfer. The answer rests on the general definition.
- 2025–2026 adequacy decisions: none found. Absence is confirmed by secondary sources only.

## Q3. NCA controls (ECC, CCC, DCC) and cloud hosting

### Takeaway
NCA's ECC and CCC are **mandatory** only for government entities and private organisations that own, operate or host Critical National Infrastructure (CNI), plus their CSPs. For other private organisations they are "strongly encouraged" best practice. A private consumer app is probably not directly bound. However, contracts with hospitals or government (data-sharing agreements, platform integrations) usually pass ECC, CCC and DCC requirements down to the vendor, and NHIC telehealth guidance requires hosting in KSA.

### Cited Findings
- **ECC.** It binds government bodies and private organisations owning, operating or hosting CNI. The NCA "strongly encourages all other organizations" to use it as best practice. Subdomain 4-2 covers cloud and hosting. — [NCA ECC-2:2024](https://cdn.nca.gov.sa/api/files/public/upload/86e09090-44e4-481f-bc28-355673607654_ECC--2024-EN.pdf); [NCA ECC](https://nca.gov.sa/ecc-en.pdf)
- **CCC.** The CCC (CCC-2:2024) extends the ECC to cloud. Cloud service tenants (CSTs) are defined as organisations that own or operate CNI and use cloud. CSPs that serve only private organisations without CNI are excluded unless they also serve in-scope CSTs. An earlier draft had a broader scope, so check the current version. A 2026 "Guide to CCC for CSPs" (GCCC-CSP-2:2026) exists. — [NCA CCC-2:2024](https://cdn.nca.gov.sa/api/files/public/upload/6d5408a3-d8e6-4e96-963b-2c7198e5b7c2_CCC-2-2024-EN-.pdf); [NCA GCCC](https://cdn.nca.gov.sa/api/files/public/upload/a341fa97-dd72-476a-9ea0-2545edd1d90c_GCCC.pdf)
- **NHIC telehealth guidance.**
  - Telehealth systems should comply with the PDPL, NDMO national privacy requirements and the cybersecurity authority.
  - **Data storage should be hosted within Saudi Arabia's geographical boundaries.**
  - A telehealth licence can be revoked for medical errors.
  - The document is roughly 3.5 years old.
  - Source: [NHIC Telehealth Application Guidelines](https://nhic.gov.sa/standards/Telehealth/TelehealthApplicationGuidelines.pdf)

### Inferences
- **Hospitals bring NCA obligations with them.** Many Saudi hospitals, especially MOH, Health Cluster and university hospitals, are government entities bound by ECC, CCC and DCC. Vendors receiving their data via API or a DSA should expect contractual flow-down: in-Kingdom hosting on a CST-licensed/NCA-assessed CSP, ECC-aligned controls, possibly third-party cybersecurity assessment.
- **CST cloud framework (background knowledge, unverified).** The CST Cloud Computing Regulatory Framework requires CSPs serving Saudi customers to register with CST. NDMO/SDAIA data classification (Top Secret / Secret / Restricted / Public) applies mainly to public-entity data. Government data classified "Restricted" or higher generally cannot leave KSA.

### Gaps
- I did not fetch the NCA Data Cybersecurity Controls (DCC-1:2022) or the CST Cloud Computing Regulatory Framework text, so their scope and localisation clauses are unverified.
- I did not confirm whether health-sector entities are designated CNI. This is likely for major hospitals but unconfirmed.

## Q4. MOH, NHIC and SHC health data rules: HIE, standards, EHR and telehealth, app approval

### Takeaway
There is no single standalone Saudi "EHR law" for consumer apps that I could confirm. The health-specific layer consists of NHIC/SeHE standards and policies:
- IS0303 Saudi Health Information Exchange Policies, which include consent and access control;
- IS0101 Saudi eHealth Security and Privacy;
- the Telehealth Application Guidelines, which include in-Kingdom hosting.

Integrating with MOH platforms (Sehhaty, the HIE) requires MOH approval and data use agreements. An app that delivers telehealth or clinical services falls under MOH facility licensing.

### Cited Findings
- **Health Information Exchange.** Access to personal health information through the exchange requires verification of consents managed under the Saudi HIE Consent and Access Control Policy. Research access requires a data use agreement between the requester and the exchange. — [NHIC IS0303 Saudi HIE Policies v1.0](https://nhic.gov.sa/standards/Policies/IS0303-Saudi-Health-Information-Exchange-Policies-v1.0.pdf); [MOH mirror](https://www.moh.gov.sa/en/Ministry/ehealthstd/Documents/eHealth%20Standards%20Files/Policies/IS0303%20Saudi%20Health%20Information%20Exchange%20Policies%20v1.0.pdf)
- **eHealth security and privacy standard.** The Saudi eHealth Security and Privacy standard IS0101 v1.0 (Saudi Health Council / NHIC) exists. — [NHIC IS0101](https://nhic.gov.sa/standards/General/IS0101-Saudi-eHealth-Security-and-Privacy-IS-v1.0.pdf). Note: these NHIC/SeHE documents are about 10–12 years old.
- **Telehealth.** The NHIC Telehealth Guidelines frame licensing around MOH-licensed healthcare facilities and require in-KSA hosting. — [NHIC Telehealth Guidelines](https://nhic.gov.sa/standards/Telehealth/Telehealth-Application-Guidelines.pdf). Secondary sources conflict: one says a separate telehealth licence is required, another says only facility-level licensing applies. — [neelim.com](https://www.neelim.com/blog/telemedicine-licensing-gcc-2026); [swissmena.com](https://swissmena.com/2026-regulations-healthcare-businesses-saudi-arabia/) (both unverified vendor blogs)
- **Sehhaty.** Third-party apps can reportedly integrate with Sehhaty via official APIs, subject to MOH approval, and with patient consent. — [moidshams.dev (vendor, non-official)](https://moidshams.dev/services/healthcare-app-ksa)
- **Patient experience of consent.** A study of Sehhaty users found consent felt procedural, and users had limited control over visibility, deletion and sharing. — [ScienceDirect 2026 study](https://www.sciencedirect.com/org/science/article/pii/S2160955126000082)

### Inferences
- **Information-only apps.** A consumer app that only stores records and explains them, without providing care, may not need an MOH facility or telehealth licence. If it offers clinician consultations, it likely does. This is uncertain.
- **Hospital-sourced data.** Data coming from hospitals and government platforms will carry the source's obligations: consent verification, DSAs, NHIC interoperability standards (HL7/FHIR), and in-KSA hosting.

### Gaps
- I could not confirm the current MOH process (2025–2026) for approving third-party health apps, or an official Sehhaty/Nphies API programme for consumer apps.
- I could not confirm any 2026 health-data-specific regulation, such as a "Health Data Law" or SHC health data governance regulation. Vendor claims of "2026 healthcare regulations effective 1 Jan 2026" are unverified.

## Q5. SFDA: is an AI app that explains lab results Software as a Medical Device?

### Takeaway
It depends on intended use and claims. SFDA MDS-G010 (AI/ML devices) and MDS-G027 (software / digital health, Aug 2025) say intended use decides whether software is a medical device. Software for diagnosis, management or prediction of disease from medical data is regulated and needs a Medical Device Marketing Authorization (MDMA). A tool positioned as record storage plus plain-language explanation, with no diagnostic or treatment recommendations, is more likely non-device. Flagging abnormal results or suggesting conditions pushes it toward SaMD.

### Cited Findings
- **MDS-G010.** "Guidance on AI/ML-enabled Medical Devices" (v1.0, dated 2023-01-03) clarifies MDMA requirements for AI/ML devices, covering technologies that diagnose, manage or predict diseases from medical data. "The intended use of AI and ML technologies will determine whether they will be regulated as a medical device." — [SFDA MDS-G010](https://sfda.gov.sa/en/guide/guidance-artificial-intelligence-and-machine-learning-aiml-enabled-medical-devices-mds-%E2%80%93-g010); [Springer analysis](https://link.springer.com/article/10.1007/s41649-024-00285-6)
- **MDS-G027.** This digital health / software guidance (V1/250811, Aug 2025) provides a SaMD qualification decision path. Standalone software with a medical purpose is SaMD. Software that only drives hardware is not SaMD (it may be an accessory). — [SFDA MDS-G027](https://www.sfda.gov.sa/sites/default/files/2025-08/MDS-G027.pdf)
- **Other SFDA documents.** A separate "Guidance on Software as a Medical Device" (2018, updated 2024) also exists. General classification is in MDS-G008 v2.0 (13/12/2022) via MDS-REQ1. — [SFDA guide page](https://sfda.gov.sa/en/guide/guidance-software-medical-device); [MDS-G008](https://sfda.gov.sa/sites/default/files/2022-12/MDS–G008.pdf)

### Inferences
- **Classification turns on claims.** SFDA broadly follows IMDRF SaMD concepts. Explaining lab values to patients with clinical interpretation ("your HbA1c suggests diabetes") is likely "informing clinical management" and so probably SaMD. Storage, display, OCR or extraction and neutral education are likely not.
- **Practical step.** Seek an SFDA qualification opinion, and constrain marketing claims and model outputs accordingly.

### Gaps
- The MDS-G027 PDF could not be text-extracted in this session, so its specific examples (e.g. PHR apps, wellness) are unverified.
- I found no SFDA guidance specific to generative AI or LLMs.

## Q6. In-Kingdom cloud and LLM availability

### Takeaway
As of mid/late 2026, the generally available hyperscaler regions in KSA are:
- **Google Cloud Dammam (me-central2)**, sold via CNTXT;
- **Oracle Jeddah and Riyadh**;
- **AWS Saudi region**, announced for **December 2026** launch with 3 AZs.

Microsoft "Saudi Arabia East" was not confirmed live. Frontier LLMs (Gemini, Claude, GPT) do **not** appear to have confirmed in-Kingdom inference endpoints. HUMAIN's ALLaM is the main Saudi-hosted model option and is reportedly coming to Bedrock.

### Cited Findings
- **AWS.** At LEAP 2026, AWS said its Saudi region is on track for **December 2026**: SAR 19.88bn / USD 5.3bn+ investment, 3 AZs. AWS also plans up to 50 MW in Saudi's first AI Zone with HUMAIN by 2028, and ALLaM is to be available via Amazon Bedrock. — [SPA](https://www.spa.gov.sa/en/w2665748); [MCIT](https://mcit.gov.sa/en/node/256504); [Dealroom](https://dealroom.co/news/148373-aws-commits-5-3b-to-saudi-cloud-region-launching-december-2026/). I did not confirm whether it has actually launched as of 9 Dec 2026.
- **Google Cloud and Vertex AI.**
  - Vertex AI core offerings went live in Dammam in May 2024.
  - Google's locations page lists me-central2 but, per one analysis, without Gemini model features.
  - "No Gemini or partner model has a regional endpoint there"; only embeddings are in-region. This comes from one source and is unconfirmed.
  - Vertex endpoints do not guarantee in-region ML processing.
  - Saudi-billed customers purchase through CNTXT.
  - Sources: [Google Cloud locations](https://docs.cloud.google.com/vertex-ai/docs/general/locations); [Google Cloud blog](https://cloud.google.com/blog/products/identity-security/google-cloud-expands-services-in-saudi-arabia-delivering-enhanced-data-sovereignty-and-ai-capabilities); [altivate.com](https://www.altivate.com/blog/enterprise-ai-saudi-data-rules-pdpl/); [invisom.com](https://www.invisom.com/insights/data-residency-sovereign-cloud-ai-saudi-uae/)
- **Regions live as of 31 Jul 2026.** Every GA Saudi region belonged to Google (Dammam) or Oracle (Jeddah me-jeddah-1, Riyadh me-riyadh-1). Microsoft Saudi Arabia East was listed, but neither its live status nor its Foundry/OpenAI model availability could be confirmed. — [vision2030.ai / altivate summary](https://vision2030.ai/sectors/technology/saudi-arabia-cloud-regions/)

### Inferences
- **Claude.** No source shows Anthropic, OpenAI or Google frontier models with in-KSA inference. Claude via Bedrock may follow AWS's Saudi region, but that is speculative.
- **Realistic architectures:**
  - (a) Store records in-KSA (GCP Dammam, Oracle, STC Cloud, or AWS once live), and send only minimised or pseudonymised text abroad under SCCs.
  - (b) Use ALLaM or open-weight models hosted in-KSA for fully local processing.

### Gaps
- STC Cloud / center3 and HUMAIN ALLaM API terms: not researched.
- Azure Saudi region status: unconfirmed.

## Q7. Brief comparison: UAE and Egypt

### Takeaway
The **UAE** is stricter than KSA for health data. Federal Law No. 2 of 2019 (ICT in Health Fields) imposes default localisation, with a closed list of exceptions in Ministerial Resolution 51/2021. **Egypt's** PDPL (Law 151/2020) became operational with Executive Regulations issued Nov 2025. It requires PDPC licences for controllers and processors, and a **separate licence for cross-border transfers**. Its one-year grace period ended around Nov 2026.

### Cited Findings
- **UAE.**
  - Resolution 51/2021 sets out a closed list of about 10 exceptions to the health-data localisation rule: treatment abroad, overseas labs, approved research, insurance, government cooperation, simple wearables, pharmacovigilance, telemedicine, patient request, and others approved.
  - Conditions often include patient consent, encryption, minimum necessary data and an in-UAE copy.
  - Health data is excluded from the federal PDPL (Decree-Law 45/2021). The UAE PDPL executive regulations were still not on the official portal as of Sep 2026.
  - Sources: [Healthcare World](https://healthcareworld.com/uae-health-data-localisation-in-2022/); [Kayrouz & Associates](https://www.kayrouzandassociates.com/insights/cross-border-data-transfers-under-uae-law-in-2026); [recordinglaw.com](https://www.recordinglaw.com/world-laws/world-data-privacy-laws/uae-data-privacy-laws/)
- **Egypt.**
  - The Executive Regulations (decree reported as No. 816 of 2025) were issued around 1–2 Nov 2025.
  - Most controllers and processors need a PDPC licence or permit.
  - Cross-border transfers need a separate PDPC licence (reported as Art. 16).
  - There is a one-year compliance period, ending about Nov 2026.
  - Sources: [CMS](https://cms.law/en/are/legal-updates/egypt-s-pdpl-executive-regulations-issued-one-year-compliance-countdown-begins); [Baker McKenzie](https://www.bakermckenzie.com/en/insight/publications/2026/01/egypt-important-data-protection-update); [Clyde & Co](https://www.clydeco.com/en/insights/2026/01/egypt-regulatory-update-on-data-privacy); [Kennedys](https://www.kennedyslaw.com/en/thought-leadership/article/2026/egypt-s-pdpl-the-compliance-countdown-has-begun)

### Inferences
- **Ranking for an app sending health data to US LLMs:** UAE is hardest (localisation plus a closed exception list), then Egypt (licence per transfer), then KSA (SCCs plus risk assessment, but trending toward localisation by default).

### Gaps
- Egypt's health-data-specific rules (sensitive data licensing conditions) were not detailed in the sources found.

## Practical compliance checklist by intake method (synthesised; inference, not legal advice)

**Baseline (all channels):**
- Register as a controller on SDAIA's NDGP.
- Appoint a DPO.
- Keep a RoPA.
- Run a DPIA covering sensitive data and new AI technology.
- Publish an Arabic and English privacy notice.
- Collect explicit, granular, withdrawable consent.
- Restrict access to health data to the minimum staff necessary (Art. 23, unverified).
- Have a 72-hour breach notification process.
- Handle data-subject requests within 30 days.
- Set retention and destruction rules.
- Sign processor contracts.
- Host the primary store in KSA (NHIC guidance, plus the likely 2027 amendment).
- Align with the ECC as best practice.
- Get an SFDA qualification view on whether the app is SaMD.

**1. Patient self-upload.**
- The app is the controller, and the legal basis is explicit consent.
- Show notice at upload.
- Warn users about third-party data in documents.
- Minimise and pseudonymise before any foreign LLM call.

**2. Patient-authorised API from a hospital.**
- The hospital is the disclosing controller, and the app becomes an independent controller.
- Patient consent must be verified at the hospital or HIE (NHIC IS0303 consent policy).
- Expect hospital security due diligence and NCA control flow-down if the hospital is a government entity.

**3. Hospital-to-app data sharing agreement.**
- Define roles: controller-to-controller or controller-to-processor.
- The DSA should cover purpose limitation, security (ECC/CCC/DCC), in-KSA hosting, breach cooperation, audit rights and onward transfers, including LLM sub-processors.
- If the hospital is public, expect NDMO data classification and sharing-policy requirements; data classed "Restricted" or higher stays in KSA.

**4. Government platform access (Sehhaty, NHIC HIE, Nphies).**
- MOH/NHIC approval and a data use agreement are required.
- Expect CNI-level NCA controls and in-KSA hosting.
- Cross-border LLM processing is likely disallowed or heavily restricted.

**Cross-border to Anthropic, OpenAI or Google.**
- Treat each call as a PDPL Art. 29 transfer.
- Identify a permitted purpose: the contract with the data subject.
- Execute Saudi SCCs (C2P module) with each provider.
- Complete a Transfer Regulation Art. 7 risk assessment before the first transfer.
- Apply minimisation: de-identify, zero data retention, no training on data.
- Get separate explicit consent for the transfer.
- Watch for the registration duty for transferring controllers under the draft amendments.
- Prefer in-KSA models (ALLaM, self-hosted open weights) for identifiable data.
