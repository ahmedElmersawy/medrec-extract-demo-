# Health information exchanges and patient-record access routes: UAE, Egypt, Kuwait, Qatar, Bahrain, Oman (as of Dec 2026)

Scope note: research done 2026-12-09 using web search only (16 search calls, no full-page fetches). Most findings come from search-result summaries of official pages, app-store listings and news. Anything marked "unverified" should be checked before it is relied on. **No source found in any of these countries documents a public, patient-authorised third-party developer API (SMART on FHIR or similar) for a national or emirate HIE.**

## UAE: Malaffi (Abu Dhabi), NABIDH (Dubai), Riayati (federal/MOHAP + EHS): data, patient access, third-party access, sandboxes

### Takeaway
All three UAE exchanges hold rich longitudinal records, and patients can view them in government or authority apps (Malaffi Health Portal, DHA app, Al Hosn / EHS app). None publishes an open third-party developer or patient-access FHIR API. Access for providers is mandated, and HIE access for insurers and TPAs is only expected. For a startup the realistic routes are: (1) the patient manually exports or shares documents or screenshots from these apps or portals, which the app then ingests; (2) a formal partnership or sandbox with DoH Abu Dhabi (HealthX / regulatory sandbox / "living lab"); (3) becoming or partnering with a licensed facility that connects to the HIE. In every case UAE health-data localisation rules apply.

### Cited Findings
**Malaffi (Abu Dhabi HIE, DoH)**
- Malaffi went live in 2019 (end of July), about six months after Abu Dhabi Health Data Services (ADHDS) signed a contract with New Zealand vendor Orion Health. The first four connected providers were SEHA, Cleveland Clinic Abu Dhabi, Danat El Emarat and Oasis. The goal was to connect more than 2,000 public and private providers. — [Healthcare IT News](https://www.healthcareitnews.com/news/europe/four-healthcare-providers-abu-dhabi-start-using-malaffi-hie-platform)
- The Malaffi Health Portal (patient-facing) launched on 11 Oct 2022 at GITEX. It shows doctor visits, lab results, radiology reports, medications, allergies, conditions, immunisations and discharge summaries. — [DoH](https://www.doh.gov.ae/en/news/DoH-and-Malaffi-launch-the-Malaffi-Health-Portal); [Zawya](https://www.zawya.com/en/business/abu-dhabis-department-of-health-launches-malaffi-health-portal-1381423); [WAM](https://wam.ae/en/details/1395303091231)
- Patients log in with a verified UAE Pass account or with email after verifying Emirates ID. The portal is web-based (healthportal.malaffi.ae) and also an app. At launch the app was on iOS, with Android to follow. The DoH page now lists both stores. — [Gulf Business](https://gulfbusiness.com/en/2022/health-care/gitex-global-abu-dhabis-doh-launches-malaffi-health-portal); [Gulf News](https://gulfnews.com/living-in-uae/health/how-abu-dhabi-residents-can-access-all-the-medical-data-through-the-new-malaffi-service-1.1665673063190); [DoH Malaffi page](https://www.doh.gov.ae/en/featured/malaffi)
- A patient app was first previewed at Arab Health 2020. — [DoH](https://doh.gov.ae/en/news/Malaffi-unveils-its-game-changing-patient-app-at-Arab-Health-2020)
- DoH sets HIE requirements for providers on its HIE resources page: a Minimum Data Set, new 2026 Data Standards for data sent from source EMRs, and a circular requiring providers to connect minimum datasets, including an "E-Prescription API Integration", within six months. These obligations fall on providers feeding the HIE. They are not consumer APIs. — [DoH HIE resources](https://www.doh.gov.ae/en/resources/HIE) (search summary; exact circular date not verified)

**NABIDH (Dubai HIE, DHA)**
- More than 10.41 million medical records were on NABIDH by end of June 2025. — [DHA news](https://www.dha.gov.ae/en/media/news/995) (search summary; exact DHA article attribution among the DHA news results not verified)
- A 2025 study found that 1,527 of 2,572 facilities in the study population were integrated into NABIDH by March 2025. — search summary of [u.ae Digital health ecosystem](https://u.ae/en/about-the-uae/digital-uae/whole-of-government-approach/digital-health/digital-health-ecosystem) (primary study not fetched)
- NABIDH uses a consent model: with consent, clinicians can see allergies, medications and procedures. Patients can change consent through the facility or DHA's call centre (800 342). — [Gulf News](https://gulfnews.com/living-in-uae/health/emergency-in-dubai-nabidh-ensures-doctors-know-your-medical-history-instantly-1.1709821130174)
- NABIDH publishes Interoperability and Data Exchange Standards for connecting facilities (provider-side). — [DHA NABIDH standards PDF](https://www.dha.gov.ae/uploads/102022/NABIDH%20Policies%20&%20Standards%20-%20Interoperability%20and%20Data%20Exchange%20Standards2022100429.pdf)
- The DHA app lets patients view their own and family members' medical records, including appointments, lab results and medications. Login is via DHA account, UAE Pass or biometrics. — [DHA news 2022](https://www.dha.gov.ae/en/media/news/762); [DHA app on the App Store](https://apps.apple.com/ae/app/dha/id6471334093)
- Salama, DHA's own EMR across its facilities, integrates more than 30 clinical and administrative systems and holds more than 5 million patient records. Its patient view covers appointments, prescriptions and results. A 2018 DHA item describes earlier patient access through the "Sehhaty" app / MyChart. — [WAM](https://www.wam.ae/en/article/hszretqd-dha-upgrades-salama-electronic-medical-record); [Gulf News](https://gulfnews.com/uae/health/dha-upgrades-electronic-medical-record-system-1.88244727); [DHA news 2018](https://dha.gov.ae/en/media/news/505)
- I found no NABIDH-specific consumer app. Patient viewing appears to go through the DHA app and facility apps. — gap noted after a [search of DHA news](https://dha.gov.ae/en/media/news/979)

**Riayati (federal National Unified Medical Record, MOHAP) and EHS**
- Riayati is the UAE's national unified medical record, a central repository launched by MOHAP with DoH, EHS and DHA. — [MOHAP About Riayati](https://mohap.gov.ae/en/riayati/about-numr); [The National, Dec 2021](https://www.thenationalnews.com/health/2021/12/04/uae-launches-riayati-national-medical-records-database)
- EHS's own EMR is "Wareed", which feeds Riayati with more than 50% of northern-emirates health data across 17 hospitals. — [Gulf News](https://gulfnews.com/uae/health/uae-launches-unified-medical-records-platform-for-all-patients-1.84167227)
- Riayati is integrated with Malaffi and NABIDH, giving nationwide exchange. — [DoH: integration between Riayati, Malaffi and NABIDH](https://www.doh.gov.ae/en/news/uae-health-authorities-announce-successful-integration-between-riayati-malaffi-and-nabidh); [Abu Dhabi Media Office](https://www.mediaoffice.abudhabi/en/health/ministry-of-health-and-prevention-and-department-of-health-abu-dhabi-partnership-facilitates-access-to-patient-records-across-abu-dhabi-and-other-emirates/)
- Riayati is integrated with the Al Hosn app for vaccination records. — [u.ae](https://u.ae/en/about-the-uae/digital-uae/whole-of-government-approach/digital-health/Digital-health-ecosystem)
- The EHS app offers appointment booking and other services, and imports wearable vitals via Apple Health. The search did not confirm that it displays full Riayati records. — [EHS app page](https://ehs.gov.ae/en/about-us/smart-applications-of-ehs/ehs-app); [App Store](https://apps.apple.com/ae/app/mohap-shefaa/id1163379015)
- Riayati publishes a confidentiality and data-privacy policy and a "Get Connected" page for facilities (provider onboarding). — [Riayati privacy policy V1.2](https://riayati.mohap.gov.ae/resources/Riayati_Confidentiality_and_data_privacy_policy_V1.2.pdf); [Riayati Get Connected](https://riayati.mohap.gov.ae/connected-symbol.html)
- MOHAP's "Emirates Health Platform" was showcased at World Health Expo 2026. Its developer-access status is unknown. — [MOHAP](https://mohap.gov.ae/en/w/emirates-health-platform-continues-participation-at-world-health-expo-2026)
- A 2025 Al Tamimi analysis of a "2025 UAE Health Data Mandate" expects insurers and TPAs to seek governed access to the HIEs. This is a prediction, not an existing programme. — [Al Tamimi](https://www.tamimi.com/law-update/the-healthcare-issue/articles/the-2025-uae-health-data-mandate-new-legal-risks-for-the-market/)

**Innovation programmes and sandboxes (Abu Dhabi DoH)**
- HealthX (startAD + DoH, launched 2024): successful applicants get access to the DoH regulatory sandbox and UAE de-identified data. — [DoH](https://www.doh.gov.ae/en/news/startad-and-doh-launch-healthx-to-advance-abu-dhabi-as-global-biotech-and-life-sciences-hub)
- May 2026: DoH opened Abu Dhabi's "Living Lab" to global innovators to test and scale health solutions. — [DoH](https://www.doh.gov.ae/en/news/ad-opens-its-living-lab-to-the-world-to-accelerate-the-future-of-health-)
- October 2026: DoH published an "AI Clinician Framework" on how AI clinician systems may be studied safely. It was announced at the Abu Dhabi Future Health Summit. — [WAM](https://www.wam.ae/en/article/17hh7ki-doh-publishes-clinician-framework-guide)
- October 2026: Future Health and Bridge for Billions launched a programme for about 50 emerging-market entrepreneurs, covering regulatory navigation and health-system integration. — [Khaleej Times](https://www.khaleejtimes.com/uae/abu-dhabi-opens-doors-health-innovators-africa-asia-global-programme)
- DoH also has an MoU with Microsoft on an AI-powered platform, and an innovations hub page. — [DoH MoU](https://www.doh.gov.ae/en/news/doh-signs-a-memorandum-of-understanding-with-microsoft-to-create-an-ai-powered-phif-); [DoH Innovations](https://www.doh.gov.ae/en/featured/Innovations)

**Data rules: Federal Law No. 2 of 2019 (ICT in health fields)**
- By default the law prohibits storing, processing, generating or transferring health data relating to UAE health services outside the UAE. — [Baker McKenzie](https://www.bakermckenzie.com/-/media/files/insight/publications/2019/03/bmham-client-alert--uae-issues-law-to-protect-health-data-and-restrict-its-transfer-outside-the-country--march-2019_updated.pdf?la=en)
- Ministerial Resolution No. 51 of 2021 created about ten exceptions, granted case by case by emirate health authorities. More than half require patient approval. Under one route, a copy must be kept in the UAE. — [US ITA](https://www.trade.gov/market-intelligence/united-arab-emirates-regulations-limit-cross-border-health-data-flows); [Simmons & Simmons](https://www.simmons-simmons.com/en/publications/ckqawj1qk1peh0b86levdqzvm/uae-health-data-law-update); [Latham & Watkins](https://lw.com/thoughtLeadership/lw-new-uae-law-regulates-healthcare-data)
- Unless a transfer squarely fits a listed exemption, separate emirate health-authority approval is needed. — [Al Tamimi](https://tamimi.com/law-update-articles/setting-healthy-boundaries-regulated-exemptions-to-restrictions-on-the-transfer-the-health-data-outside-of-the-uae)
- The executive regulation is Cabinet Resolution No. 32 of 2020. — [uaelegislation.gov.ae](https://uaelegislation.gov.ae/en/legislations/1444/download) (search summary)

### Inferences
- There is no evidence of a CMS-style patient-access mandate in the UAE. The HIEs are provider-to-provider exchanges plus authority-run patient viewers, so a consumer app cannot "connect to Malaffi" the way a US app connects to Epic via SMART on FHIR.
- The lowest-friction ingestion path is patient-initiated: PDF/image export or screenshots from the Malaffi Health Portal, DHA app, facility apps and lab reports, followed by OCR/LLM extraction on-device or on UAE-hosted infrastructure.
- Any server-side processing of UAE patients' health data by a startup should assume UAE in-country hosting (e.g., UAE cloud regions), or reliance on a Resolution 51 exemption with patient consent. Sending data to an LLM API hosted outside the UAE is a material legal risk without an exemption. This is inference; get legal advice.
- The best institutional route is the Abu Dhabi DoH sandbox / HealthX / Living Lab, which explicitly offers sandbox and de-identified data access. No source shows it offering live patient-record API access to consumer apps.

### Gaps
- No public Malaffi, NABIDH or Riayati developer portal, FHIR endpoint documentation or third-party app certification programme was found. Whether the Malaffi Health Portal offers a bulk "download my record" export (PDF/CCD) was not confirmed.
- No dedicated DHA sandbox / innovation programme with data access was found in this search.
- No source confirmed the HIE's internal standards (HL7 v2 vs FHIR) in 2026. Orion Health is the confirmed Malaffi vendor as of 2019, and whether that is still true is unverified.
- Whether Resolution 51 of 2021 has been amended since 2021 is unverified. The UAE PDPL (Federal Decree-Law 45/2021) largely excludes health data covered by sector law, and that was not researched here.

## Egypt: UHIA, MOHP digital health, lab chains, PDPL 151/2020

### Takeaway
Egypt has no consumer-accessible national health record or HIE yet. Universal Health Insurance (UHIS) digitisation is facility- and system-level and still rolling out by governorate, so the practical source of patient data is private lab chains' apps and WhatsApp/PDF results. The PDPL Executive Regulations (issued Nov 2025, published Dec 2025) start a one-year compliance window ending around Nov/Dec 2026. Under them, processing health (sensitive) data and transferring it abroad each need a PDPC license or permit.

### Cited Findings
- July 2026: Egypt digitised 265 primary healthcare facilities and launched a UHIS pilot in Minya. — [Ahram Online](https://english.ahram.org.eg/News/573309.aspx)
- A planned unified national digital platform would link patient records and medical histories across facilities, with AI and telemedicine. — [Zawya](https://www.zawya.com/en/business/technology-telecom/egypt-plans-unified-digital-platform-to-link-patient-records-across-health-facilities-637922)
- June 6, 2026: President El-Sisi urged faster completion of UHIS digitalisation. — [Presidency](https://www.presidency.eg/EN/قسم-الأخبار/أخبار-رئاسية/news06062026/); [Daily News Egypt](https://www.dailynewsegypt.com/2026/06/06/al-sisi-reviews-universal-health-insurance-rollout-approves-wage-increase-for-ambulance-workers/)
- Egypt signed a compact to extend health insurance to 18.5 million more people by 2030. This means the UHIS is still phased, not national. — [Ahram Online](https://english.ahram.org.eg/News/583191.aspx)
- An integrated digital system supporting the National Digital Health Strategy is in development. A 2025 agreement links the strategy to UHIS. — [Egypt Today](https://www.egypttoday.com/Article/1/146755/Egypt-develops-integrated-digital-system-to-support-National-Digital-Health); [Cairo Governorate](https://cairo.gov.eg/en/news/news-eng/2025/1957c5f5e39c4227be70e6777c57c92e)
- MCIT launched a digital platform to communicate with UHIS beneficiaries (date unclear). — [Amwal Al Ghad](https://en.amwalalghad.com/?p=192296)
- Al Borg Laboratories has a patient app ("alborglab") for accessing results and sharing them with physicians, plus an "Al Borg Diagnostics" app (rated 1.8/5) and an AlborgScan app. — [alborglab, App Store](https://apps.apple.com/us/app/id1452067856); [Al Borg Diagnostics](https://apps.apple.com/us/app/id1556243062); [AlborgScan](https://apps.apple.com/ml/app/alborgscan/id1557327819)
- Al Mokhtabar's results app appears to be "EchoLab", listed under AL MOKHTABAR (MOAMENA KAMEL LABORATORIES) LLC, for accessing and sharing results. — [EchoLab, App Store](https://apps.apple.com/cz/app/echolab/id1438043859)
- Aggregator "Check Me Health" books tests across labs including Al Mokhtabar and Al Borg, and delivers results in-app or via WhatsApp. — [App Store](https://apps.apple.com/us/app/id1497864884)
- Private lab chains give printed reports at the branch and deliver results electronically, with channels varying by lab. — [Kantesti lab report atlas](https://www.kantesti.net/lab-report-atlas/egypt/) (low-authority source)
- PDPL 151/2020: health, genetic and biometric data and children's data are "sensitive". The Executive Regulations were issued 1 Nov 2025 and published 25 Dec 2025, starting a one-year compliance period. — [CMS](https://cms.law/en/are/legal-updates/egypt-s-pdpl-executive-regulations-issued-one-year-compliance-countdown-begins); [Clyde & Co, Jan 2026](https://www.clydeco.com/en/insights/2026/01/egypt-regulatory-update-on-data-privacy); [Kennedys 2026](https://www.kennedyslaw.com/en/thought-leadership/article/2026/egypt-s-personal-data-protection-law-the-compliance-countdown-has-begun)
- The decree number is disputed: most sources cite MCIT Decision No. 816 of 2025, while Chambers cites No. 81 of 2025. — [CMS](https://cms.law/en/are/legal-updates/egypt-s-pdpl-executive-regulations-issued-one-year-compliance-countdown-begins); contradicted by [Chambers](https://chambers.com/articles/a-first-look-at-egypt-s-personal-data-protection-executive-regulations)
- Controllers and processors need a PDPC license (ongoing) or permit (time-bound). Permit categories include processing sensitive data and cross-border transfer (Art. 16). Per the statute, licenses last three years. — [Chambers 2026 guide](https://chambers.com/practice-guides/guides/data-protection-privacy-2026/egypt/law-and-practice); [Latham PDPL vs GDPR](https://www.lw.com/en/offices/admin/upload/SiteAttachments/Egypts-Personal-Data-Protection-Regime-vs-the-GDPR-A-Comparison.pdf)

### Inferences
- In Egypt the realistic intake is patient-uploaded lab PDFs, images and WhatsApp-delivered reports (Al Borg, Al Mokhtabar and others) plus paper documents photographed by the patient. An extraction-first AI app fits this market well.
- A startup processing Egyptian users' health data should plan for a PDPC license plus a sensitive-data permit, and a cross-border transfer license if using non-Egyptian cloud or LLM APIs. Since the compliance grace period ends around late 2026, this applies now.
- Partnerships with lab chains (direct result feeds) would be commercial B2B deals. No public lab APIs were found.

### Gaps
- No patient-facing UHIA app that exposes medical records was identified. Whether UHIA/MOHP systems offer any API was not found.
- No evidence of FHIR adoption in Egypt's national systems was found. Vodafone/DXC is reported as a UHIS platform provider, but the date is unclear. — [LaingBuisson](https://www.laingbuissonnews.com/imtj/news-imtj/another-step-to-a-universal-health-system-in-egypt/)
- PDPC fee schedules and actual license processing times for health-data controllers are unknown.

## Qatar, Kuwait, Bahrain, Oman: patient apps and any export/API

### Takeaway
Each country runs government-controlled patient apps with read access to lab results and records: Qatar (HMC "Lbaih", PHCC "Nar'aakom", MyHealth portal), Kuwait ("Salem", Nov 2025), Bahrain ("Sehati" on I-SEHA), Oman ("Shifa", on Al-Shifa/NEHR). None offers a documented third-party API or FHIR patient access. Export is at most downloading reports or certificates as documents.

### Cited Findings
**Qatar**
- Nar'aakom belongs to PHCC (primary care), not HMC. It shows the health card, appointments, e-prescriptions, lab results and clinical summaries. — [Nar'aakom, App Store](https://apps.apple.com/ae/app/naraakom/id1540048654); [PHCC patient portal](https://phcc.gov.qa/Patient-Portal)
- HMC launched the "Lbaih" app in July 2025. It gives real-time access to lab results, medications, allergies, procedures, vitals, immunisations and radiology reports. — [QNA, Jul 2025](https://qna.org.qa/en/News-Area/News/2025-7/20/hmc-launches-lbaih-app-to-facilitate-access-to-medical-services); [HMC Lbaih FAQ](https://www.hamad.qa/EN/Patient-Information/Lbaih/Pages/FAQs.aspx)
- 28 July 2026: HMC added radiology results from all its hospitals to Lbaih's Medical File. Reports appear after physician approval. — [HMC news](https://hamad.qa/EN/news/2026/July/Pages/HMC-Introduces-New-Digital-Services-on-Its-Lbaih-Mobile-Application.aspx); [QNA](https://qna.org.qa/en/News-Area/News/2026-7/28/hmc-launches-new-services-on-lbaih-mobile-app)
- The MyHealth portal shows lab results, medications and appointments across HMC and PHCC. Not all results are displayed, and some take up to 3 days. Medical reports are requested via HMC's Medical Reports service. — [HMC Medical Reports FAQ](https://www.hamad.qa/EN/Medical-Reports/Pages/FAQ.aspx)

**Kuwait**
- The MOH launched "Salem" on 20 Nov 2025, replacing "Kuwait Seha" / Q8Seha. It shows medical records, lab and radiology results, prescriptions, vaccinations and family records. Login is via Kuwait Mobile ID. MOH says more than 100 million health records have been consolidated into one platform. — [Arab Times](https://www.arabtimesonline.com/news/moh-launches-salem-app-to-expand-secure-access-to-healthcare-services); [e.gov.kw Salem page](https://e.gov.kw/sites/kgoenglish/Pages/ApplicationPages/Application-Salem.aspx); [App Store](https://apps.apple.com/app/id1446985492)
- The older app let users download sick leaves and medical reports. — [App Store (Q8Seha)](https://apps.apple.com/de/app/q8seha/id1446985492)

**Bahrain**
- I-SEHA is the MOH's National Health Information System: a unified electronic medical record for citizens and expatriates, with a patient online portal. — [bahrain.bh Digital Health Integration](https://bahrain.bh/wps/portal/en/BNP/BahrainAtAGlance/DigitalHealthIntegration)
- The "Sehati" app (iGA, the eGovernment Authority) supports appointments, viewing records, and viewing or downloading vaccination records and medical reports or certificates from primary care and government sources. — [Sehati, App Store](https://apps.apple.com/bh/app/sehati/id1271662173)
- The MOH offers medical-records request e-services. — [MOH Bahrain Medical Records](https://www.moh.gov.bh/Services/MedicalRecords?lang=en); [Patient Information e-service](https://www.moh.gov.bh/eServices/PatientInformation?lang=en)

**Oman**
- The MOH "Shifa" app is the community gateway to the National Unified Health Record. It covers health records, history, dependents, prescriptions, labs, immunisations, procedure reports, vitals, documents, appointments and virtual consultations. It was launched in 2021. — [MOH Oman Shifa page](https://moh.gov.om/en/other/shifa-app/); [Times of Oman](https://timesofoman.com/article/110436-omans-health-ministry-launches-shifa-app)
- Login uses an OTP to the mobile number registered with the MOH. Per the 2021 launch report, the civil number must first be activated by facility medical-records staff. App Store rating is about 3.0/5. — [App Store](https://apps.apple.com/us/app/shifa-oman/id1455936672); [Times of Oman](https://timesofoman.com/article/110436-omans-health-ministry-launches-shifa-app)
- "Nahr Al-Shifa" / NEHR integrates public and private institutions into one e-health record keyed on civil ID. — [MOH Oman DG IT & Digital Health](https://www.moh.gov.om/en/hospitals-directorates/directorates-and-centers-at-hq/directorate-general-of-information-technology-and-digital-health/)

### Inferences
- Across the GCC, the patient-held route (screenshot or download of reports from Lbaih, Nar'aakom, Salem, Sehati or Shifa) is the only route available today without government partnership. Kuwait and Oman's mobile-ID/OTP-gated apps make automated scraping both technically fragile and likely a terms-of-use or legal problem.
- National data-localisation and health-data laws in Qatar, Kuwait, Bahrain and Oman were not researched here but should be assumed restrictive. Qatar's PDPPL (Law 13/2016) and Bahrain's PDPL (Law 30/2018) treat health data as sensitive (from background knowledge, unverified in this session).

### Gaps
- No public developer/API programme found for HMC, PHCC, Kuwait MOH, Bahrain iGA/MOH or Oman MOH.
- Whether any of these apps support structured export (FHIR, CCD, Apple Health Records) is unknown, and no evidence was found.
- Qatar MOPH's national health record / HIE status was not researched.

## EHR vendors and patient-access FHIR

### Takeaway
Confirmed in this session: Orion Health built Malaffi (2019), and DHA's Salama historically offered "MyChart" patient access, which indicates Epic. Other vendor attributions are from background knowledge and unverified. No source found shows patient-facing SMART-on-FHIR (third-party app) access enabled at any GCC or Egyptian site.

### Cited Findings
- Malaffi's vendor is Orion Health (contract via ADHDS; live 2019). — [Healthcare IT News](https://www.healthcareitnews.com/news/europe/four-healthcare-providers-abu-dhabi-start-using-malaffi-hie-platform)
- DHA's 2018 news describes patient record access via "Sehhaty"/MyChart linked to Salama. MyChart is Epic's patient portal brand. — [DHA news](https://dha.gov.ae/en/media/news/505) (search summary; Epic attribution is inference from the MyChart name)
- EHS runs "Wareed" as its EMR. — [Gulf News](https://gulfnews.com/uae/health/uae-launches-unified-medical-records-platform-for-all-patients-1.84167227)
- InterSystems markets FHIR/HealthShare products generally. No source in this search ties it to a UAE HIE. — [InterSystems FHIR](https://www.intersystems.com/fhir/)

### Inferences
- Background knowledge, not verified in this session: SEHA (Abu Dhabi) and EHS Wareed run Cerner/Oracle Health, Cleveland Clinic Abu Dhabi runs Epic, and HMC Qatar runs Cerner. If correct, the underlying EHRs technically support FHIR R4 patient-access endpoints. Enabling third-party app registration is an organisational decision, and there is no regulatory push like US 21st Century Cures. Treat open patient-access FHIR as unavailable unless a specific provider confirms otherwise.
- A possible bilateral route is approaching individual Epic or Oracle Health sites (e.g., CCAD) for a SMART-on-FHIR app registration. This would still be subject to UAE localisation and DoH approval, and no precedent was found.

### Gaps
- Vendor contracts for SEHA, CCAD, HMC, Kuwait MOH, Bahrain I-SEHA and Oman Al-Shifa were not confirmed by sources in this session. Oman's Al-Shifa is understood (unverified) to be an in-house MOH system.
- Whether Epic's or Oracle's patient-access FHIR is enabled for any Middle East customer was not found.
