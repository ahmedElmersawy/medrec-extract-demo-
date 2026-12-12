# EHR and payer patient-access APIs for a consumer health app (as of Dec 2026)

Research date: 2026-12-09. About 20 searches and fetches. Many vendor-detail claims come from third-party integrator guides (Medblocks, Nirmitee, Nango) because the official Epic documentation pages were too large or JS-rendered to fetch in full. These are flagged where used. **US-only** items are marked.

---

## 1. SMART on FHIR patient access (standalone launch, OAuth2, US Core / USCDI): how it works for a third-party patient app

### Takeaway
A patient app registers once per vendor (or per hospital), discovers the hospital's FHIR base URL from a vendor endpoint directory, and sends the patient through an OAuth2 authorization-code flow (SMART standalone launch) where they log in with their portal credentials (e.g. MyChart). The app then gets a patient-scoped token and reads US Core FHIR R4 resources. Long-lived access depends on refresh tokens (`offline_access`), and vendors restrict those for public clients.

### Cited Findings
- SMART: if the app requested `offline_access` and the EHR issued a `refresh_token`, the app can get a new access token with the same scope after the old one expires, with no user interaction — [HL7 SMART App Launch](https://www.hl7.org/fhir/smart-app-launch/app-launch.html); [SMART 1.0.0](https://hl7.org/fhir/smart-app-launch/1.0.0/)
- Epic's app principles: apps must protect credentials, including access and refresh tokens. Patient-facing apps must get consent and let users revoke it — [fhir.epic.com Documentation](https://fhir.epic.com/Documentation)
- On Epic, a patient-facing app needs JWT authentication (a confidential client with a key) to receive a refresh token, so patients don't have to log in each time. No lifetime is stated on the page fetched — [fhir.epic.com Documentation](https://fhir.epic.com/Documentation?docId=patientfacingfhirapps)
- Epic's US patient-access FHIR APIs first went live in December 2016 — [open.epic FHIR](https://open.epic.com/Interface/FHIR)
- MEDITECH says US Core FHIR R4 should be used for USCDI data — [MEDITECH Patient Access API FAQ](https://home.meditech.com/en/d/restapiresources/pages/patientaccessapisfaqs.htm)
- athenahealth's FHIR R4 follows OAuth 2.0 and SMART App Launch. Patient-access apps must handle one login having access to several patients' records, e.g. proxy access — [athenahealth FHIR security IG](https://docs.mydata.athenahealth.com/fhir-r4/security.html)
- TEFCA IAS and third-party aggregators return records largely as FHIR `DocumentReference` resources: visit notes, lab results, procedure records, often wrapping C-CDA documents that can be converted into structured FHIR — [Flexpa](https://www.flexpa.com/blog/flexpa-is-a-tefca-ias-provider)
- Epic supports an International Patient Summary `$summary` operation (`/api/FHIR/R4/Patient/<id>/$summary`) from its May 2025 version onward — [fhir.epic.com Documentation](https://fhir.epic.com/Documentation?docId=patientfacingfhirapps)

### Inferences
- Typical data from a US Core read-only patient app: Patient, AllergyIntolerance, Condition, Observation (labs and vitals), MedicationRequest, Immunization, Procedure, DiagnosticReport, DocumentReference (clinical notes / C-CDA / sometimes PDFs via Binary), Encounter, CarePlan, CareTeam, Goal. This follows from USCDI v1/v3 and US Core scopes. I did not fetch a per-vendor resource list.
- Pipeline design: expect a mix of discrete FHIR JSON and base64 or attachment documents (C-CDA XML, PDF, RTF) inside DocumentReference → Binary. A document-extraction layer is still needed even when FHIR APIs exist.
- The IPS `$summary` operation on Epic could matter outside the US because IPS is an international standard. Whether non-US Epic sites expose it to patient apps is unverified.

### Gaps
- No primary-source refresh-token lifetimes for Epic or Oracle patient apps. Community sources from 2016–2022 report inconsistent Epic refresh-token behaviour for patient apps ([Google group 2016](https://groups.google.com/g/smart-on-fhir/c/K7N0dXMZUJc); [2022 sandbox issue](https://groups.google.com/g/smart-on-fhir/c/Vc3B8q8ROcw)).
- I did not fetch ONC Lantern (lantern.healthit.gov), the ONC dashboard that monitors certified FHIR endpoints, in this session. Its current state is unverified.

---

## 2. Epic (open.epic / Epic on FHIR): registration, cost, auto-distribution, per-hospital enablement, non-US sites

### Takeaway
Registration on fhir.epic.com is free and self-service. A **read-only, patient-facing app that uses only US Core (USCDI v1/v3) APIs** and is marked "Ready for Production" has its client ID automatically distributed to Epic customers, reportedly within about 48 hours. Hospitals can opt out of auto-download. Auto-distribution is a **US Health Systems** mechanism that follows the ONC certification mandate. No source confirms that Saudi or UAE Epic sites expose patient-access FHIR endpoints to third-party apps.

### Cited Findings
- Epic on FHIR is described as "a free resource for developers." The steps are: create the app in the sandbox → select only US Core/USCDI v1 or v3 APIs → set redirect URIs, public docs, T&Cs, audience = patients → mark "Ready for production" — [Medblocks, Jun 2025, updated Jun 2026](https://medblocks.com/blog/get-your-patient-app-live-on-epic-in-48-hours)
- Auto-distribution criteria: patient-facing; built in the Epic on FHIR sandbox; only US Core APIs; read-only; either no refresh tokens or client secrets/keys handled properly; marked ready for production. A single unsupported scope disqualifies the app and forces the manual, per-organization process. Distribution happens "within 48 hours" — [Medblocks](https://medblocks.com/blog/get-your-patient-app-live-on-epic-in-48-hours)
- Similar criteria from another guide (checked Nov 2026): read-only, patient audience, "Enable Auto-download", no refresh tokens or per-site credentials. The health system must also be licensed for the USCDI APIs and must not have turned off auto-download — [Nirmitee](https://nirmitee.io/blog/epic-mychart-integration-guide/)
- Epic's vendor-services material describes automatic client distribution as applying to **US health systems** — [Epic Vendor Services OEC09](https://vendorservices.epic.com/Resources/OEC09). This came from a search-result summary; I did not read the page directly.
- Production FHIR endpoint directory: https://open.epic.com/MyApps/Endpoints. Epic covers more than half of US inpatient beds — [Medblocks](https://medblocks.com/blog/get-your-patient-app-live-on-epic-in-48-hours)
- Non-Community-Member developers are bound by open.epic's "For Developers" and "For Everyone" terms. Wisconsin law governs disputes. The terms reference 45 CFR 170.407 (an ONC certification condition) — [fhir.epic.com](https://fhir.epic.com/Documentation?docId=patientfacingfhirapps)
- Optional paid support is available through Epic Vendor Services. Pricing was not found — [fhir.epic.com](https://fhir.epic.com/Documentation?docId=patientfacingfhirapps); [Epic Vendor Services](https://vendorservices.epic.com/Resources/OEC12)
- **Saudi Arabia:** Johns Hopkins Aramco Healthcare (JHAH) went live on Epic on 26 Jan 2018, the first in KSA. More than 36,000 patients registered for MyChart soon after launch — [Becker's](https://www.beckershospitalreview.com/ehrs/johns-hopkins-aramco-healthcare-in-saudi-arabia-goes-live-on-epic-ehr.html); [Epic](https://www.epic.com/epic/post/3243). A peer-reviewed study later counted 125,538 MyChart-registered patients at JHAH — [PMC8802122](https://pmc.ncbi.nlm.nih.gov/articles/PMC8802122)
- **UAE:** Cleveland Clinic Abu Dhabi runs Epic and received HIMSS Stage 7 in Nov 2016 — [Epic](https://epic.com/epic/post/cleveland-clinic-abu-dhabi-first-stage-7-award-winner-uae)

### Inferences
- For US Epic sites, the cheapest and fastest path is a confidential-client, read-only US Core patient app that qualifies for auto-distribution. Cost is roughly $0 in fees and days of effort, plus engineering.
- For GCC Epic sites (JHAH, Cleveland Clinic Abu Dhabi, and others), the mandate that drives auto-distribution does not apply. Even if the FHIR APIs are technically installed, assume each site must license, enable, and agree to a third-party patient app by contract. Plan on direct business development with each hospital's IT and legal teams, likely months.
- JHAH and Cleveland Clinic Abu Dhabi's large MyChart populations mean patients there can at least download records manually (PDF / C-CDA "Download my record" style exports). This supports a document-upload intake channel as the practical GCC fallback.

### Gaps
- No official Epic statement found on whether non-US Epic customers appear in the open.epic endpoint list or receive auto-distributed client IDs.
- Epic's own "Automatic Client Record Distribution" page was not readable in full. The criteria above rely on 2025–2026 third-party guides.
- Patient-app refresh-token lifetime on Epic was not found in primary sources.

---

## 3. Oracle Health (Cerner) Millennium / Soarian, MEDITECH, athenahealth, InterSystems, Veradigm

### Takeaway
Oracle Health has the most "register once, reach everywhere" consumer model outside Epic. Registering a consumer app in code Console provisions it to **all active** Millennium and Soarian consumer-access FHIR endpoints, and fees are optional. MEDITECH and athenahealth are reported to need per-organization enablement. InterSystems TrakCare is large in the GCC and advertises FHIR and SMART on FHIR, but has no public third-party patient-app program. Veradigm was not researched successfully.

### Cited Findings
**Oracle Health (Cerner)**
- Steps: accept the Oracle Health API Terms → review the docs → (recommended) attest to the CARIN Code of Conduct → register in code Console (https://code-console.cerner.com, CernerCare account) → (recommended) test in the sandbox. After registration the app is provisioned to "all active Oracle Health Millennium Platform and Soarian Clinicals FHIR API consumer access endpoints," which are published in machine-readable form — [Oracle docs: API Access and Fees](https://docs.oracle.com/en/industries/health/millennium-platform-apis/mfacc/index.html)
- Fees are optional value-added services: OPN membership $500/yr, a further OPN-only service $3,000/yr, Millennium Platform environment access $5,000/yr. Fees apply to certified APIs, and access to them is possible without paying — [Oracle docs](https://docs.oracle.com/en/industries/health/millennium-platform-apis/mfacc/index.html); [Oracle API page](https://www.oracle.com/health/developer/api/)
- The sandbox console is separate (code-console.sandboxcerner.com), per community forum posts — [Oracle forums](https://forums.oracle.com/ords/apexds/post/my-client-id-for-an-app-created-in-sandbox-is-not-getting-l-1663)
- A Feb 2026 forum question on dynamic client registration for patient apps went unanswered officially — [Oracle forums](https://forums.oracle.com/ords/apexds/post/dynamic-client-registration-and-automatic-client-id-distrib-4567)
- Oracle Health in the GCC: Mubadala Health (UAE) runs Oracle Health EHR on OCI (Apr 2023) — [Oracle](https://www.oracle.com/middleeast/news/announcement/mubadala-health-to-run-oracle-health-electronic-health-records-on-oci-2023-04-24/). Al Rajhi Medicine (KSA) is digitizing with Oracle (Jan 2026) — [Oracle](https://www.oracle.com/news/announcement/alrajhi-medicine-to-digitize-its-healthcare-operations-with-oracle-2026-01-27/)

**MEDITECH (Expanse / Greenfield)**
- Developers request access to Greenfield Workspace through a form. Credentials come after acceptance. Greenfield access does **not** give access to customer data — [MEDITECH Greenfield](https://ehr.meditech.com/meditech-greenfield); [Greenfield resources](https://ehr.meditech.com/ehr-solutions/greenfield-resources)
- There is no self-serve OAuth console; Greenfield support provisions clients manually — [Nango](https://nango.dev/docs/api-integrations/greenfield-meditech/how-to-register-your-own-greenfield-meditech-api-oauth-app.md) (third party)
- Each MEDITECH hospital must register the app individually. Production endpoints are in MEDITECH's public endpoint directory. Supports SMART v1/v2 US Core patient scopes — [Medblocks](https://medblocks.com/docs/patient-access/meditech) (third party)
- Patient access API requirements doc — [MEDITECH PDF](https://home.meditech.com/en/d/customerservicearticles/otherfiles/patientaccessapirequirements.pdf)

**athenahealth**
- Register on the Developer Portal to get a client ID and secret. Development uses a shared preview practice. Production FHIR R4 base: https://api.platform.athenahealth.com/fhir/r4 — [athenahealth security IG](https://docs.mydata.athenahealth.com/fhir-r4/security.html); [Developer Portal](https://athenahealth.com/developer-portal)
- Selecting "Certified APIs only" reportedly skips the Technical Request Form and covers the USCDI read-only patient scopes — [Nirmitee](https://nirmitee.io/blog/athenahealth-api-fhir-integration-developer-guide/) (third party; unverified)

**InterSystems (TrakCare / HealthShare)**
- TrakCare supports HL7 FHIR and SMART on FHIR, and offers a patient engagement product (Personal Community) — [InterSystems TrakCare](https://www.intersystems.com/products/trakcare/); [TrakCare patient access](https://www.intersystems.com/uk/trakcare/patient-access)
- GCC deployments: Medcare (UAE) adopted TrakCare partly for UAE HIE requirements — [InterSystems](https://www.intersystems.com/cl/success-stories/medcare-trakcare-digital-transformation-journey/). Al Zahra Hospital Dubai's TrakCare is hosted in InterSystems' UAE data centre — [Khaleej Times](https://www.khaleejtimes.com/kt-network/al-zahra-hospital-dubai-partners-with-intersystems-to-implement-trakcare-unified-health-information-system?amp=1). Mediclinic Middle East selected InterSystems — [InterSystems](https://www.intersystems.com/news/mediclinic-middle-east-selects-intersystems-to-support-a-culture-of-excellence/). TrakCare is also offered as a service in the Middle East — [Gulf News](https://gulfnews.com/uae/health/launching-trakcare-as-a-service-in-the-middle-east-1.2258961)

### Inferences
- Oracle Health is the most promising vendor for a "register once" approach that might reach non-US sites, because Oracle says "all active consumer access endpoints." Whether GCC Millennium domains have consumer FHIR endpoints active is unknown and should be checked against Oracle's machine-readable endpoint list.
- For TrakCare in the GCC, any patient-app FHIR access would be a per-hospital project (TrakCare FHIR or HealthShare). There is no public developer self-registration.
- Rough effort and cost for US coverage: Epic and Oracle together cover most US hospitals at about $0 in mandatory fees, about 1–4 weeks of engineering, and days for registration. MEDITECH and athena add per-organization work.

### Gaps
- Veradigm/Allscripts: no data gathered in this session.
- No confirmation that any GCC Oracle, Epic, or InterSystems site exposes patient-access FHIR to third-party apps.
- Oracle and MEDITECH approval timelines are not documented.

---

## 4. US rules forcing access (Cures Act, information blocking, HTI rules) and why they don't apply outside the US — **US-only**

### Takeaway
Free, no-special-effort access exists in the US because ONC certification requires a standardized patient-access API (the §170.315(g)(10) criterion, under HTI-1/4/5) and because information-blocking rules bind US "actors." Those actors are US providers, certified-health-IT developers, and HINs/HIEs. HHS has been enforcing information blocking since Sept 2025. None of this binds a hospital in KSA or the UAE, so there the same vendor software is simply optional and licensed.

### Cited Findings
- The information-blocking prohibition covers three actor types: health care providers, developers of certified health IT, and HINs/HIEs. Definitions are in 45 CFR 171.102 — [ONC Information Blocking Actors](https://healthit.gov/resources/information-blocking-actors/); [eCFR Part 171](https://www.ecfr.gov/current/title-45/subtitle-A/subchapter-D/part-171/subpart-A)
- HHS announced active enforcement of information blocking on 3 Sept 2025, with a joint HHS-OIG/ONC enforcement alert on 4 Sept 2025 — [Alston & Bird, Feb 2026](https://www.alston.com/en/insights/publications/2026/02/information-blocking-enforcement-2026)
- HTI-5 final rule (published 26 Oct 2026): removes 14 of 60 certification criteria and revises 7 (34 removals had been proposed). It removes HTI-1's AI/DSI transparency requirements, centres certification on FHIR-based APIs, and leaves the HTI-4 criteria unchanged. Effective dates vary: some 60 days after publication, some 1 Jan 2027, one 1 Jan 2030 — [Holland & Knight, 28 Oct 2026](https://www.hklaw.com/en/insights/publications/2026/10/hti5-promotes-deregulatory-certification-actions); [Reed Smith](https://www.reedsmith.com/our-insights/blogs/health-industry-washington-watch/102o6vt/onc-finalizes-hti-5-de-regulating-less-than-anticipated-and-punting-on-informati/)
- HTI-5 did **not** change the information-blocking definitions or exceptions. Proposed changes to the manner/infeasibility/TEFCA exceptions and to automated or AI access were not finalized and may come back in HTI-6 — [Holland & Knight](https://www.hklaw.com/en/insights/publications/2026/10/hti5-promotes-deregulatory-certification-actions)
- Epic's auto-distribution is tied to "ONC-mandated" US Core APIs and to US health systems — [Medblocks](https://medblocks.com/blog/get-your-patient-app-live-on-epic-in-48-hours); [Epic Vendor Services](https://vendorservices.epic.com/Resources/OEC09)

### Inferences
- These are US federal regulations (45 CFR Parts 170/171) that attach to US actors and the US certification program. A GCC hospital is not an "actor," and the vendor's US certification obligations govern its certified US product, not foreign deployments. This reasoning comes from the actor definitions; no source states it explicitly for KSA or the UAE.
- In KSA and the UAE, the relevant levers are national: the MOH Unified Health File / Sehhaty app, NPHIES, Abu Dhabi's Malaffi, Dubai's NABIDH, and data-protection law (KSA PDPL). None of these currently offer a documented third-party patient-app API (see section 7).

### Gaps
- I did not confirm from the HTI-5 text that §170.315(g)(10) itself was retained, though the "centres on FHIR APIs" framing strongly suggests it was.

---

## 5. TEFCA Individual Access Services (IAS) — **US-only**

### Takeaway
TEFCA has been live since Dec 2023. IAS lets a patient-chosen app retrieve records across QHINs after **IAL2 identity proofing** (CLEAR, ID.me, Persona). An app can become a TEFCA Participant/IAS provider through a QHIN, or, much more easily, build on an existing IAS provider such as Flexpa without joining TEFCA itself. Epic Nexus supports FHIR-based IAS, and MyChart Central lets a patient authorize many Epic organizations at once; Epic lists it as available from late 2026.

### Cited Findings
- IAS is the TEFCA exchange purpose that lets individuals electronically request and receive their own information — [ASTP/ONC TEFCA history](https://healthit.gov/resources/data-liquidity-affordability-and-access-the-history-growth-of-tefca/); [ONC TEFCA updates, Feb 2026](https://healthit.gov/wp-content/uploads/2026/02/2026-02-19_TEFCA_Updates_Presentation_508.pdf)
- Epic Nexus IAS via FHIR requirements: the app must be a TEFCA Participant/Subparticipant for the T-IAS purpose, usually by contracting with a QHIN. It needs an active RCE Directory entry, and its QHIN must support FHIR. It registers with Epic Nexus by emailing QHINSupport@epic.com with client name, prod/non-prod HCIDs, redirect URIs, and JWKS URLs. It must be a **confidential client** with a JWKS URL; PKCE is not required. UDAP dynamic registration is testable on open.epic, and production depends on each customer. T-IAS is the only supported purpose — [open.epic TEFCA IAS](https://open.epic.com/Home/Interoperate/TEFCA/IAS)
- Patients complete **IAL2** identity verification under the IAS SOP (v2.1). Apps must not query every directory entry; they first run an XCPD query through their QHIN to Epic Nexus, which returns HCIDs of likely-matching organizations — [open.epic TEFCA IAS](https://open.epic.com/Home/Interoperate/TEFCA/IAS)
- MyChart Central: a "community" scope lets the patient authorize all linked organizations at once. The token response carries a subject token per organization, which the app exchanges via RFC 8693 token exchange at each organization's /token. Epic lists it as available starting late 2026. A refresh token is optional — [open.epic TEFCA IAS](https://open.epic.com/Home/Interoperate/TEFCA/IAS); [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/epic-rolls-out-new-feature-give-patients-easier-share-medical-records-health-apps)
- Flexpa became a TEFCA IAS provider in Oct 2025 (announced 21 Oct 2025, updated 22 Nov 2026). It queries **Kno2 and CommonWell** QHINs, and identity proofing is IAL2 through **CLEAR, ID.me, or Persona** (Persona added Nov 2026). It has matched patients at 88,000+ facilities in production. Records arrive as FHIR DocumentReference (often C-CDA convertible to FHIR). Authorizations last 90 days with automatic token refresh. Flexpa is "request-only," and apps built on it do **not** need to become a QHIN, Participant, or Subparticipant — [Flexpa](https://www.flexpa.com/blog/flexpa-is-a-tefca-ias-provider)
- HealthEx launched a patient-directed record-sharing platform with Epic via TEFCA — [Healthcare IT News](https://healthcareitnews.com/news/healthex-epic-turn-patient-directed-access-medical-records); [Fierce Healthcare](https://www.fiercehealthcare.com/health-tech/interoperability-push-gathers-steam-healthex-launches-platform-patients-share-health)
- An industry source cites 474M+ documents exchanged and 70K+ sites since go-live (Mar 2026), and cautions that "Live ≠ instant nationwide coverage for your app" — [Topflight](https://topflightapps.com/ideas/tefca-playbook-patient-data/) (secondary)
- CMS Health Tech Ecosystem pledges (2025–2026) include IAS-type patient apps such as xCures — [CMS](https://www.cms.gov/initiatives/health-technology-ecosystem/overview/pledge-demo-showcase/xcures)

### Inferences
- Becoming an IAS provider directly means a QHIN contract, the TEFCA Terms of Participation and IAS SOP obligations (privacy and security, often including a HIPAA-like posture), an IAL2 proofing vendor, an RCE Directory entry, and per-network onboarding. That is realistically 6–12+ months and significant compliance cost. Using an aggregator such as Flexpa is the fast path.
- IAS is US-only: it requires US identity proofing (US documents and credit-header data for CLEAR/ID.me) and US-located TEFCA participants. It cannot reach GCC hospitals.

### Gaps
- QHIN pricing for IAS participation was not found.
- I did not confirm the official RCE count of live IAS providers in 2026.

---

## 6. CMS Blue Button 2.0 and payer Patient Access APIs (CMS-9115-F, CMS-0057-F) — **US-only**

### Takeaway
Blue Button 2.0 gives OAuth2 access to Medicare FFS claims (Parts A/B/D) for 64M+ enrollees as FHIR (CARIN BB-style ExplanationOfBenefit, Patient, Coverage), with free sandbox and production approval. Under CMS-9115-F, MA, Medicaid/CHIP, and QHP issuers must run FHIR Patient Access APIs. CMS-0057-F adds prior-authorization data from 1 Jan 2027, and payer usage metrics are reported starting 2026. Each payer runs its own app registration; aggregators (Flexpa) consolidate them.

### Cited Findings
- Blue Button 2.0: claims data for more than 64M Medicare enrollees in FHIR/JSON. v3 adds partially adjudicated claims, more Part D data, and StructureDefinition/CodeSystem. Developers start in the sandbox with synthetic data, then get production credentials after meeting requirements and CMS approval. Enrollees can withhold demographics. Access duration depends on app category: one-time (1 hour, no refresh), ongoing (13 months, then re-authorization), research (no expiry, reviewed every 2 years). Cost is not mentioned — [CMS Blue Button API docs](https://bluebutton.cms.gov/api-documentation/)
- CMS-0057-F: impacted payers must meet the API requirements generally from **1 Jan 2027**. The Patient Access API adds prior-authorization requests and decisions (excluding drugs). Annual Patient Access API usage metrics begin in 2026 — [CMS-0057-F fact sheet](https://www.cms.gov/newsroom/fact-sheets/cms-interoperability-prior-authorization-final-rule-cms-0057-f); [CMS presentation](https://www.cms.gov/files/document/cms-interoperability-prior-authorization-final-rule-presentation-3-26-24.pdf); [Federal Register](https://www.federalregister.gov/documents/2024/02/08/2024-00895/medicare-and-medicaid-programs-patient-protection-and-affordable-care-act-advancing-interoperability)
- CMS recommends CARIN for Blue Button IG STU 2.0.0 for the Patient Access API (plus US Core, PDex, and others) — [CMS APIs and IGs](https://www.cms.gov/priorities/key-initiatives/burden-reduction/implementation-guides-standards/application-programming-interfaces-apis-and-relevant-standards-and-implementation-guides-igs)
- Patient Access API FAQ (payer obligations, app vetting limits) — [CMS FAQ](https://www.cms.gov/priorities/key-initiatives/burden-reduction/interoperability/frequently-asked-questions/patient-access-api)

### Inferences
- Payer data is claims-shaped (ExplanationOfBenefit, Coverage) plus clinical data the payer holds (US Core, labs where available). It is useful for medication and visit history but not rich notes.
- Not applicable to GCC: Saudi NPHIES is an insurer–provider claims exchange, not a consumer API.

### Gaps
- Blue Button production-access requirements (privacy policy, demo review) and timelines were not captured in detail. The Production Access guide was not fetched.

---

## 7. Practical engineering and GCC applicability

### Takeaway
Engineering relies on vendor endpoint directories (Epic open.epic endpoints list, Oracle's machine-readable consumer endpoint list, the MEDITECH directory, ONC Lantern), confidential clients for refresh tokens, and parsers for both discrete FHIR and document payloads. In Saudi Arabia and the UAE there is **no documented patient-authorized third-party API channel** as of Dec 2026, from either hospital EHRs or national platforms. Patient-mediated document export and upload, or bilateral hospital agreements, are the realistic routes.

### Cited Findings
- Endpoint directories: Epic https://open.epic.com/MyApps/Endpoints — [Medblocks](https://medblocks.com/blog/get-your-patient-app-live-on-epic-in-48-hours). Oracle consumer endpoints are in machine-readable form — [Oracle docs](https://docs.oracle.com/en/industries/health/millennium-platform-apis/mfacc/index.html). MEDITECH has a public endpoint directory — [Medblocks](https://medblocks.com/docs/patient-access/meditech)
- Apple Health Records publishes vendor-specific integration guidelines for Epic, MEDITECH, and others, a useful reference for patient-app connection norms — [Apple](https://support.apple.com/guide/healthregister/apde63dd3f84/web)
- KSA: FHIR is not yet the main national exchange standard. Use is mostly financial and administrative (NPHIES), and clinical FHIR exchange to the national repository is the "next" focus — [FHIR packages: SA jurisdiction](https://packages.fhir.org/jurisdictions/SA)
- KSA: the MOH Unified Health File is accessed by citizens and residents through the **Sehhaty** app. No third-party API is documented — [MOH Unified Health File](https://www.moh.gov.sa/en/Ministry/Unified-Health-File)
- KSA: MOH Saudi Health Information Exchange policies cover provider-to-provider exchange — [MOH HIE policies](https://www.moh.gov.sa/en/Ministry/eParticipation/Policies/Pages/Policy.aspx?PID=5). The 2019 SeHE plans are dated — [MOH 2019 presentation](https://apehc.ehealth.org.hk/2019/presentation/Eng%20Tarek%20Hakeem.pdf)
- KSA: the National Guard Health Affairs (MNGHA) publishes an eServices API page, contents not reviewed — [MNGHA APIs](https://mngha.med.sa/english/eServices/apis/Pages/default.aspx)

### Inferences
- GCC strategy: (1) document upload/OCR of patient-portal exports (MyChart PDFs or C-CDA, Sehhaty reports) as the default channel; (2) bilateral SMART-on-FHIR partnerships with individual Epic, Oracle, or TrakCare hospitals that agree to enable the app. This is contractual, and each site needs its own client ID; (3) watch national HIEs (Malaffi, NABIDH, the Saudi Unified Health File) for future patient-consent APIs.
- US strategy: direct SMART on FHIR to Epic and Oracle (free, fast), plus an aggregator (Flexpa, or HealthEx-style TEFCA IAS) for breadth, plus Blue Button and payer APIs for claims.

### Gaps
- Not verified: whether Malaffi (Abu Dhabi), NABIDH (Dubai), or the Saudi Unified Health File offer any consumer or third-party API in 2026. No sources found.
- ONC Lantern status and figures were not fetched.
- No source confirms GCC Epic, Oracle, or TrakCare sites exposing patient-facing FHIR to external apps. Treat this as **unknown, likely no without a direct agreement**.
