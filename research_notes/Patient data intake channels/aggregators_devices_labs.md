# Third-party aggregators, phone health platforms, wearables, lab and pharmacy data sources for a consumer medical-records app (as of Dec 2026)

Research date: 2026-12-09. Market focus: Saudi Arabia / GCC first, then global.

**Overall finding:** nearly every "pull the patient's records" aggregator is **US-only**. They are built on US rules and networks: CMS Patient Access APIs, the ONC Cures Act, TEFCA Individual Access Services (IAS), Carequality, CommonWell, HIPAA and IAL2 identity proofing. None of the sources reviewed showed any Saudi or GCC coverage. For KSA/GCC, the realistic channels are wearables and phone health platforms, which are global, and **patient-uploaded documents** (PDFs, CCDA, exports). The main national app, Sehhaty, has no public third-party API.

## 1. Aggregators: which serve consumer/patient-directed apps, pricing, non-US coverage

### Takeaway
Flexpa, Health Gorilla (Patient Access/IAS), b.well, Particle (via IAS) and Metriport are the main patient-directed or record-retrieval options. All are US-only and depend on US networks: payer Patient Access APIs, TEFCA IAS, Carequality and CommonWell. Flexpa is the only one with a fully published price list, from $20k/yr. The rest are sales-led. 1upHealth appears to be retiring its patient-mediated product. None is useful for Saudi or GCC patient data.

### Cited Findings
**Flexpa** (patient-directed, US)
- Published annual platform pricing:
  - Startup: $20,000/yr, up to 5,000 eligible users, 1,000 IAL2 verifications, $5 overage
  - Growth: $50,000/yr, up to 50k users
  - Scale: $130,000/yr, up to 150k users
  - Omni: $350,000/yr, up to 500k users
  - Infrastructure: $900k+/yr

  Every tier includes OAuth consent, a FHIR REST API and an available BAA. — [Flexpa pricing](https://flexpa.com/pricing)
- Add-ons are about $5k each on lower tiers: C-CDA to FHIR, C-CDA to PDF, claims-to-clinical normalization, SMART Health Links and an MCP server. Proprietary network connections cost $10k. — [Flexpa pricing](https://flexpa.com/pricing)
- Flexpa is a "Request-only IAS Provider" on TEFCA. It can request patient information but cannot share data out. Its network covers health plans: Medicare, Medicare Advantage and Medicaid Patient Access APIs, plus proprietary connections to commercial plans. It also retrieves provider EHR and C-CDA data. — [Flexpa pricing](https://flexpa.com/pricing)
- The consumer Flexpa app is free on web, iOS and Android. — [Flexpa pricing](https://flexpa.com/pricing)
- Pricing conflict: an older page showed $2.00–$2.50 per patient link per month. Third parties list "$65k/yr" and "$350k/yr". The current flexpa.com/pricing table above is authoritative. — [new.flexpa.com/pricing](https://new.flexpa.com/pricing); [SourceForge](https://sourceforge.net/software/product/Flexpa/); [Medblocks](https://medblocks.com/docs/comparisons/flexpa)
- The page never mentions non-US coverage. All its constructs are US-specific (HIPAA, IAL2, Medicare). — [Flexpa pricing](https://flexpa.com/pricing)

**Health Gorilla** (QHIN, IAS)
- Self-described as the only dual-designated QHIN and QHIO. Its QHIN status enabled the Treatment and Individual Access Services use cases. — [Health Gorilla QHIN](https://healthgorilla.com/home/company/qhin)
- Its Patient Access product launched in September 2023. It offers:
  - real-time IAL2 consumer identity validation
  - one-tap IAS queries across Health Gorilla's network, CommonWell and Carequality
  - an out-of-the-box platform or a FHIR-based API

  — [HC Innovation Group](https://hcinnovationgroup.com/interoperability-hie/trusted-exchange-framework-and-common-agreement-tefca/news/53073144/health-gorilla-enables-individual-access-queries-of-national-health-networks); [Health Gorilla IAS](https://healthgorilla.com/home/use-cases/ias)
- Under the CMS Health Tech Ecosystem, Health Gorilla accepts identity assertions only from CMS-approved verifiers (currently CLEAR and ID.me). — [CMS](https://www.cms.gov/initiatives/health-technology-ecosystem/overview/pledge-demo-showcase/health-gorilla)
- Health Gorilla also runs a lab network for diagnostic orders and results. — [Health Gorilla docs](https://developer.healthgorilla.com/docs/diagnostic-network)
- Under TEFCA, consumer apps must agree to the Common Agreement terms and voluntarily comply with HIPAA privacy rules. — [HealthIT.gov TEFCA history (Feb 2026)](https://healthit.gov/resources/data-liquidity-affordability-and-access-the-history-growth-of-tefca/); [NBC/CNBC](https://www.nbcnewyork.com/news/business/money-report/your-health-records-are-coming-to-new-apps-heres-why/5657220/)
- No published pricing was found.

**Particle Health**
- Particle is sales-led, with pricing custom-negotiated on patient volume and modules. No published price was found. Tier numbers on aggregator sites are placeholders. — [apis.io Particle](https://apis.io/plans/particle-health/particle-health-plans-pricing/)
- Its current customer segments are value-based care organizations, payers, health systems, providers and digital health developers. A 2021 beta targeted consumer health apps. — [HIT Consultant 2021](https://hitconsultant.net/2021/05/03/particle-health-beta-program-launch)
- Particle uses CommonWell as its QHIN. — [Particle blog](https://particlehealth.com/blog/particle-health-selects-commonwell-health-alliance-as-their-qualified-health-information-network)
- Particle and Epic are in litigation over data use. This is a relevant risk signal. — [Health API Guy](https://healthapiguy.substack.com/p/epic-v-particle)
- HealthEx and xCures also provide TEFCA IAS for patient apps. xCures offers white-label IAS plus TEFCA connectivity. — [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/interoperability-push-gathers-steam-healthex-launches-platform-patients-share-health); [CMS xCures](https://www.cms.gov/initiatives/health-technology-ecosystem/overview/pledge-demo-showcase/xcures)

**Metriport**
- Metriport's Medical API is open source and pulls from CommonWell and Carequality. It claims "300+ million patients" and SOC 2/HIPAA compliance. — [GitHub metriport](https://github.com/metriport/metriport)
- Self-hosting the code is reportedly free, but you still pay your own network fees. The hosted service is custom-quoted on patient volume and is sales-led as of May 2026. — [apis.io](https://apis.io/plans/metriport/metriport-plans-pricing/); [xpay.sh](https://www.xpay.sh/agent-ready-index/metriport/)
- Metriport is aimed at provider and care organizations, not consumer apps. — [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/health-tech-startup-metriport-announces-new-provider-customers)

**b.well Connected Health**
- OpenAI selected b.well in January 2026 as the connectivity layer for ChatGPT Health, where consumers link their medical records. — [b.well](https://resources.icanbwell.com/?p=8184)
- b.well's "bailey" SDK combines clinical, claims, pharmacy and wearable data from 350+ sources. b.well claims 2.4M providers and 350 health plans. — [b.well CMS solutions](https://www.icanbwell.com/solutions-cms-health-technology-ecosystem/); [b.well network](https://resources.icanbwell.com/bwells-cms-aligned-network-goes-live-real-patient-data-now-exchanging-across-major-health-plans-digital-platforms-and-health-systems/)
- Its CMS Aligned Network went live in July 2026. Humana, Noom and Welldoc are partners (April 2026). — [HLTH](https://hlth.com/insights/news/b-well-noom-humana-and-welldoc-advance-interoperability-through-cms-health-technology-ecosystem-partnerships-2026-04-10); [Humana PR](https://news.humana.com/press-room/press-releases/2026/humana-goes-live-with-b-well-to-deliver-on-health-data)
- No published pricing was found. Coverage is US.

**1upHealth**
- A secondary profile says 1upHealth's patient-mediated aggregation product, "Patient Connect", is no longer sold and sunsets on 2026-09-30. The Patient Access offering for payers remains. Not verified with 1upHealth. — [yespress profile](https://yespress.io/1uphealth-inc)
- Its new product, 1up Clinical Connect, is payer-side: health plans acquire clinical data from provider EHRs. — [1upHealth PR](https://1up.health/?p=23985)

**Fasten Health** (open source)
- The self-hosted edition is free under GPL-3.0. Desktop and cloud versions are paid: the Mac App Store price is $49.99, or about $50 as a one-time license. — [SMART App Gallery](https://apps.smarthealthit.org/app/fasten-health); [App Store](https://apps.apple.com/us/app/fasten-health/id6471036301); [AlternativeTo](https://alternativeto.net/software/fasten-health/about)
- The open-source repo excludes the hosted infrastructure and commercial features of **Fasten Connect**, the commercial aggregation API. No Fasten Connect price was found. Docker image: `ghcr.io/fastenhealth/fasten-onprem:main`. — [fasten-onprem README](https://raw.githubusercontent.com/fastenhealth/fasten-onprem/main/README.md)

**Other networks**
- California's Data Exchange Framework mandates Individual Access Services as one of four exchange purposes. — [Health Gorilla IAS](https://healthgorilla.com/home/use-cases/ias)
- eHealth Exchange also offers IAS. — [eHealth Exchange](https://ehealthexchange.org/individual-access-services/)

### Inferences
- Every option here depends on US legal infrastructure: TEFCA, CMS Patient Access mandates, Carequality and CommonWell, and US identity proofing. A Saudi or GCC patient's records will not be reachable through any of them unless that patient was treated in the US. These aggregators only matter for a US expansion or for GCC patients treated in the US.
- For a demo or MVP aimed at the US, Flexpa is the cheapest predictable entry at $20k/yr with published terms. Its add-on C-CDA→FHIR/PDF conversion overlaps with what this app already does (document extraction).
- Medplum and Health Samurai (Aidbox) are FHIR servers or backends, not data sources. They are relevant only as storage for normalized data. Both work internationally because they are self-hostable, but this was not verified in this session.

### Gaps
- No sources were gathered this session for Zus Health, Human API, Validic, Redox, Health Samurai/Aidbox or Medplum. Their pricing, consumer suitability and non-US coverage remain unverified. From prior knowledge only (unverified):
  - Redox is a B2B integration engine for health systems, not consumer-facing.
  - Validic is a remote-monitoring device aggregator for providers.
  - Zus serves provider organizations.
  - Human API was acquired by LexisNexis Risk Solutions and refocused on insurance underwriting.
- No published pricing was found for Particle, Health Gorilla, b.well or Metriport hosted.
- No aggregator was found with Middle East or GCC record coverage.

## 2. Apple HealthKit Clinical Health Records

### Takeaway
Health Records on iPhone is available only in the **United States, United Kingdom and Canada**. Institution registration is limited to those three countries, and Saudi Arabia and the UAE are **not** supported. Apps need a special HealthKit health-records entitlement. Through it they receive FHIR resources (DSTU2/R4) from connected institutions. In the GCC, HealthKit is useful mainly for vitals and wellness data, not clinical records.

### Cited Findings
- Apple's support page and its institutions list say Health Records is available in Canada, the UK and the US only. The institutions list is described as partial and continuously updated. — [Apple institutions list](https://institutions.healthrecords.apple.com); [Apple support: View health records](https://support.apple.com/en-asia/105016)
- Health Records registration for healthcare institutions is open in Canada, the UK and the US only. Sharing Health app data with providers is US-only. — [Apple Healthcare – Health Records](https://apple.com/healthcare/health-records/)
- The UK and Canada launched in October 2020. Initial institutions were Oxford University Hospitals and Milton Keynes in the UK, and Women's College Hospital, St. Joseph's Hamilton and Mackenzie Health in Canada. — [Apple Newsroom 2020](https://www.apple.com/newsroom/2020/10/health-records-on-iphone-available-today-in-the-uk-and-canada)
- Quest Diagnostics delivers integrated lab results to Apple Health (US). — [Quest results](https://www.questdiagnostics.com/patients/test-results)
- Saudi Arabia's Sehhaty app integrates with Apple Health. It **reads** data from Apple Health into the patient's MOH record with permission. It does not push Saudi clinical records out to the Health app. — [App Store Sehaty](https://apps.apple.com/us/app/sehaty/id1035658331?l=en)

### Inferences
- The Apple developer doc page did not render, so entitlement and resource details come from general knowledge and should be confirmed on the page. They are:
  - the `com.apple.developer.healthkit.access` entitlement with the value `health-records`
  - `HKClinicalRecord` objects carrying FHIR DSTU2 or R4 JSON
  - record categories: allergies, clinical vitals, conditions, immunizations, lab results, medications, procedures, and (in newer iOS) coverage/insurance

  — [Apple doc (page body did not load)](https://developer.apple.com/documentation/healthkit/accessing-health-records)
- A KSA user's iPhone will have no clinical records unless the user is also a patient at a US, UK or Canadian institution. HealthKit is still valuable for vitals: heart rate, blood pressure, glucose, SpO2, ECG, medications logged in the Health app, and so on.

### Gaps
- The exact current list of HealthKit clinical types and FHIR versions was not verified (doc fetch failed).
- No Apple announcement about expanding Health Records to the Middle East was found.

## 3. Google Health Connect Medical Records (FHIR) on Android

### Takeaway
Health Connect Medical Records stores FHIR data on-device for a single individual. As of late 2026 it is still **experimental**: it is marked `ExperimentalPersonalHealthRecordApi`, and the Play policy is not finalized. It is a local store-and-share layer, not a data source: some app has to write records into it first. The docs found give no country restriction, unlike Apple Health Records.

### Cited Findings
- Medical Records extends Health Connect with medical data in HL7 FHIR format. It provides a write API, a user-facing browser, fine-grained read permissions and a read API. — [Android Developers: Medical Records](https://developer.android.com/health-and-fitness/health-connect/medical-records)
- The APIs carry the `ExperimentalPersonalHealthRecordApi` annotation and may change. "The Play Policy for Medical Records access is still being developed, and apps may need to meet additional requirements before they can be released on the Play Store." Changelog-based APIs do not exist yet. — [Android Developers: Medical Records](https://developer.android.com/health-and-fitness/health-connect/medical-records)
- The APIs ship in Jetpack Health Connect **1.1.0-beta02** and require compiling against the **Android 16 SDK**. Google recommends Jetpack over the earlier framework APIs. — [Android Developers: Medical Records](https://developer.android.com/health-and-fitness/health-connect/medical-records)
- Data categories include allergies, conditions, laboratory results, medications, vaccines and vital signs, each with a separate read permission. Data is limited to a single individual. — [Android Developers: Medical Records guide](https://developer.android.com/health-and-fitness/guides/medical-records)
- A Terra blog post dated October 2026 says the feature is still experimental. — [Terra blog](https://tryterra.co/blog/health-connect-medical-records-fhir-provenance)

### Inferences
- The docs show no country restriction. A KSA app could therefore **write** the FHIR records it extracts from uploaded documents into Health Connect, and **read** what other apps have written. A sharing ecosystem is not yet present in KSA, though, and there is no evidence that hospitals or Sehhaty write to it.
- Because the Play policy is not finalized, production release could be blocked or delayed. Plan for an extra review step.

### Gaps
- No country-availability statement was found for Medical Records. Standard Health Connect is built into Android 14+.
- The exact supported FHIR version (R4 is likely) and resource list were not confirmed in this session.

## 4. Wearables and phone health platforms: Samsung, Garmin, Fitbit/Google, Oura, Whoop, Withings

### Takeaway
These are the **most globally available** channels, including KSA and GCC, but they provide vitals and wellness data, not medical records. Key 2026 changes:
- The Fitbit Web API is being shut down in favour of the **Google Health API**, whose scopes are all Restricted and require a security review.
- Garmin **paused** new developer-program applications.
- The Samsung Health Data SDK no longer needs partner approval for read in developer mode, but does for write and distribution.

For a medical-records app these are secondary sources: they supply BP, glucose, HR, SpO2, ECG/IHRN, sleep and weight.

### Cited Findings
**Samsung Health Data SDK**
- The Data SDK can be used in developer mode without a partner request, unlike the legacy SDK. Writing data to Samsung Health requires a partner request, and the resulting access code is valid for one app. — [Samsung Data SDK overview](https://developer.samsung.com/health/data/overview.html); [Samsung FAQ](https://developer.samsung.com/health/data/faq.html)
- Read types include activity summary, skin temperature, sleep, sleep apnea, steps, water intake and user profile. Write types include blood glucose, blood oxygen, blood pressure and body composition. — [Samsung data types](https://developer.samsung.com/health/data/guide/features/data-types.html)
- v1.1.0 (March 12, 2026) added IrregularHeartRhythmNotificationType and SleepApneaType. It also added insert, update and delete for body composition, blood glucose, blood pressure, heart rate, nutrition and water intake. — [Samsung release notes](https://developer.samsung.com/health/data/release-note.html)
- Samsung is migrating partners off the legacy SDK (webinar, October 2026). — [Samsung webinar recap](https://developer.samsung.com/health/blog/en-us/2026/10/23/migrate-to-the-latest-samsung-health-data-sdk-webinar-recap)

**Fitbit / Google Health API**
- Fitbit Web API support ends 2026-09-30. The turn-off date conflicts between versions of the page: October 30 vs November 2, 2026. Either way, it is off by December 2026. Integrations must migrate to the Google Health API with Google OAuth 2.0. — [Google Health API About](https://developers.google.com/health/about)
- "All Google Health API scopes are categorized as Restricted," which requires a privacy and security review. — [Google Health API About](https://developers.google.com/health/about)
- Google provides a parity tool, and its roadmap adds data types in Q3–Q4 2026. — [Google Health newsletter Aug 2026](https://developers.google.com/health/newsletters)

**Garmin**
- The Health API is free for approved business developers. — [Garmin Health API](https://developer.garmin.com/gc-developer-program/health-api)
- Garmin paused new Connect Developer Program applications with no reopening date (Terra, September 2026). — [Terra blog](https://tryterra.co/blog/garmin-connect-developer-program-pause)
- Garmin permits AI processing of its data with disclosure and explicit consent. — [Sahha analysis Aug 2026](https://sahha.ai/blog/health-api-ai-restrictions/)

**Withings**
- The public API needs no contract: create an app in the developer dashboard. OAuth scopes are `user.info`, `user.metrics`, `user.activity` and `user.sleepevents`. The clinical platform is separate and needs a contract. — [Withings API reference](https://developer.withings.com/llms.md)

**Oura and WHOOP**
- Third-party sources say you can test with up to 10 users before app review. Some Oura metrics require a business partnership. — [Nirmitee wearable matrix Nov 2026](https://nirmitee.io/resources/wearable-data-matrix/); [Momentum blog](https://www.themomentum.ai/blog/which-wearables-are-developers-using-in-health-apps-and-why)
- AI-use terms differ by vendor: Oura depends on aggregator status, and WHOOP's terms are silent on AI. — [Sahha](https://sahha.ai/blog/health-api-ai-restrictions/)

**Unified wearable APIs**
- Terra, Junction (formerly Vital) and open-source Open Wearables offer one API across many devices. — [Terra](https://tryterra.co/wearable-data-api); [Junction docs](https://docs.junction.com/wearables/providers/introduction.md); [Open Wearables](https://www.producthunt.com/p/open-wearables/open-wearables-3)

### Inferences
- In KSA, Samsung and Apple phones dominate. Reading on-device data through HealthKit and Health Connect avoids per-vendor cloud APIs. Most wearables (Oura, Whoop, Garmin, Withings, Fitbit) sync into Apple Health or Health Connect. This is the lowest-effort path: about 2–4 weeks per platform for vitals ingestion.
- Per-vendor cloud APIs add approval risk (Garmin paused, Google Restricted-scope review). They are worth it only for server-side sync without the phone.

### Gaps
- No official 2026 Oura or WHOOP developer-terms pages were fetched.
- Typical approval timelines for the Google Health API restricted review and for Samsung partner approval are not published.

## 5. Lab companies (Quest, Labcorp, international/GCC labs)

### Takeaway
Neither Quest nor Labcorp offers a self-serve patient-results API for third-party consumer apps. Access is through partner agreements, EHR integrations or aggregators such as Health Gorilla's lab network, or for patients through MyQuest and Apple Health. Both are US-only. No public API for GCC lab chains was found.

### Cited Findings
- Quest delivers results through MyQuest and integrated results in Apple Health. It has a "Request a FHIR API" path and a form for unlisted health apps. — [Quest test results](https://www.questdiagnostics.com/patients/test-results)
- Quest's published FHIR documentation is the **Quanum EHR FHIR API**, last versioned November 2022. Access requires accepting Quest's terms through an access request form, and the API may only be distributed to authorized parties. — [Quanum EHR FHIR API Nov22](https://questdiagnostics.com/content/dam/corporate/restricted/documents/qps_qecs/Quanum_EHR_FHIR_API_Nov22.pdf); [Access request form](https://QUESTDIAGNOSTICS.COM/content/dam/corporate/restricted/documents/qps_qecs/Quanum_EHR_FHIR_API_Access_Request_Form.pdf)
- Labcorp has no open public developer portal. Access comes through health-system and biopharma integration agreements. — [apis.io Labcorp](https://apis.io/providers/labcorp/)
- Labcorp's Diagnostic Assistant is a SMART on FHIR app embedded in EHRs. — [Labcorp flyer](https://labcorp.com/content/dam/labcorp/files/d-c-launch/1006207_FLY_Diagnostic%20Assistant%20FQHC%20Flyer_NHCHC%20Event_Final.pdf)
- Health Gorilla offers a lab network for orders and results. — [Health Gorilla diagnostic network](https://developer.healthgorilla.com/docs/diagnostic-network)

### Inferences
- In the US, the easiest way to get lab results is indirect: through Apple Health Records, a TEFCA IAS aggregator, or patient-uploaded PDFs.
- In KSA and GCC, lab results will most likely arrive as PDF reports from lab chains or from Sehhaty. The app's document-extraction pipeline is the primary intake path here.

### Gaps
- No public APIs were found for GCC lab chains (Al Borg, Al Mokhtabar, Unilabs ME, and others). Not searched in depth for lack of budget, so this remains open.
- Labcorp's patient portal / Apple Health integration status was not verified.

## 6. Pharmacy: Surescripts and consumer access

### Takeaway
Surescripts Medication History is a **provider-facing** US service. It delivers 12 months of fill and claims history through certified EHR and e-prescribing systems at the point of care. No route for a consumer app to access it directly was found. Surescripts lists "patient access vendors" as a segment, but no qualification criteria were found. It is US-only.

### Cited Findings
- Medication History gives providers caring for a patient access to that patient's medication history for reconciliation. It is delivered through EHRs certified by Surescripts. — [Surescripts](https://surescripts.com/node/968); [Canvas Medical help](https://help.canvasmedical.com/articles/8047008267-surescripts-medication-history)
- The data covers 12 months from community pharmacies and from payer and PBM claims. — [Surescripts](https://surescripts.com/node/968)
- Patients can opt out of several Medication History services. — [Surescripts sitemap](https://surescripts.com/sitemap)
- EHRs require a patient-consent step before querying. — [DrChrono help](https://support.drchrono.com/help/213525978)
- Aggregators bundle pharmacy data for consumers: b.well's SDK includes pharmacy data. Claims-based medication data is also available through payer Patient Access APIs, for example via Flexpa. — [b.well](https://www.icanbwell.com/solutions-cms-health-technology-ecosystem/); [Flexpa pricing](https://flexpa.com/pricing)

### Inferences
- For a consumer app in the US, medication history is best obtained from payer claims through a Patient Access API aggregator, or from TEFCA IAS clinical data. Surescripts is not a realistic direct path.
- In KSA, dispensing data flows through national systems (for example the Wasfaty e-prescription program). No consumer API was found. Not verified this session.

### Gaps
- No source found on Surescripts' patient access vendor program terms.
- GCC pharmacy-chain APIs (Nahdi, Al-Dawaa, and others) were not researched.

## 7. Consumer exports: Apple Health export, MyChart, Blue Button, and KSA national apps

### Takeaway
Patient-initiated exports are the most **universally available** channel and fit an extraction-centric app well. The main formats are:
- Apple Health "Export All Health Data": a zip with `export.xml`, `export_cda.xml` and a `clinical-records/` folder of FHIR JSON
- MyChart / Blue Button downloads (US): CCDA, FHIR or PDF
- In KSA, Sehhaty shows lab results and medical reports, but there is **no public third-party API**

### Cited Findings
- An Apple Health export zip contains `export.xml` (all HealthKit Record elements as XML attributes), `export_cda.xml` and, when Health Records are linked, a `clinical-records` folder of JSON files. One user reported 587. This is a user report, not Apple documentation. — [Apple Discussions](https://discussions.apple.com/thread/255596049); [GitHub gist parser](https://gist.github.com/hoffa/936db2bb85e134709cd263dd358ca309); [AI Health Export guide](https://www.aihealthexport.com/guides/apple-health-xml-format)
- Saudi MOH says Sehhaty lets users view lab results, medical reports and insurance approvals. — [MOH FAQ](https://www.moh.gov.sa/en/support/faq/pages/faq26.aspx); [Sehhaty platform](https://www.moh.gov.sa/en/eservices/sehhaty/pages/default.aspx)
- In an MOH survey, lab testing was the most-requested service to add to Sehhaty (December 2024). — [MOH announcement](https://www.moh.gov.sa/en/ministry/mediacenter/ads/pages/ads-2024-12-08-001.aspx)
- Sehhaty's Google Play data-safety section states "no data shared with third parties". A 2024 interview-based wiki says the platform does not integrate with third-party software. — [Google Play Sehhaty](https://play.google.com/store/apps/details?id=com.lean.sehhaty); [PKB wiki](https://wiki.hub.patientsknowbest.com/wiki/spaces/BPFG/pages/3840475244)
- The MOH Unified Health File page also covers national record access. — [MOH Unified Health File](https://www.moh.gov.sa/en/Ministry/Unified-Health-File)
- Flexpa sells C-CDA to FHIR and C-CDA to PDF conversion add-ons, which signals that CCDA downloads are a common input format. — [Flexpa pricing](https://flexpa.com/pricing)

### Inferences
- For KSA and GCC, the practical intake stack is:
  1. Patient uploads PDFs, photos and screenshots from Sehhaty, hospital portals and lab chains, processed by the app's extraction pipeline.
  2. HealthKit and Health Connect for vitals and wearables.
  3. Optional import of an Apple Health export zip.
  4. Writing normalized FHIR back into Health Connect Medical Records on Android.
- US aggregators matter only for a later US market.
- Supporting `export_cda.xml` and the `clinical-records` FHIR JSON from an Apple export is low-effort (days) and global. However, the clinical part will only be populated for US, UK and Canadian users.

### Gaps
- MyChart download formats were not verified this session. Prior knowledge (unverified): Epic's "Lucy"/"Download My Record" produces a CCDA/XDM zip plus a human-readable view, and FHIR is available via patient-facing apps.
- The CMS Blue Button 2.0 format (FHIR R4 claims, US Medicare only) was not fetched.
- UAE and GCC national platforms (Malaffi in Abu Dhabi, Riayati, NABIDH in Dubai) and their patient-facing apps were not researched. This is an important follow-up for GCC coverage.
- Saudi NPHIES and its patient-facing APIs, if any, were not researched.
