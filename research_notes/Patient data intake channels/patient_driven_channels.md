# Patient-Driven Intake Channels for a Consumer Medical-Records App (no hospital integration) — research notes, as of 2026-12-09

Scope: channels by which a patient can get their own records into the app (KSA/GCC first, global second). Facts cite a source. Points marked [unverified] or placed under Inferences/Gaps come from background knowledge or reasoning, not from a source fetched in this session. Research budget was about 20 tool calls, so several sub-questions are only partly covered (see Gaps).

---

## 1. In-app upload: camera scanning, multi-page photos, file picking, share sheet

### Takeaway
Use the native OS scanners (VisionKit on iOS, ML Kit Document Scanner on Android) plus a system file picker and a share extension or intent filter. This is the cheapest channel with the lowest risk, and every comparable consumer app offers it. Arabic OCR should run on the server (or through a multimodal LLM), not depend on on-device text recognition.

### Cited Findings
- Google ML Kit Document Scanner API (announced 22 Feb 2024) gives Android apps a prebuilt, consistent scanning UI. The UI flow, ML models and other large assets come through Google Play services, so the app binary barely grows. It needs Android API 21+. The library is `play-services-mlkit-document-scanner`. Scanner modes run from base to full, and full mode adds ML cleanup such as stain and finger removal — [ML Kit doc scanner](https://developers.google.com/ml-kit/vision/doc-scanner); [Android Developers Blog, Feb 2024](https://android-developers.googleblog.com/2024/02/ml-kit-document-scanner-api.html); [Android guide](https://developers.google.com/ml-kit/vision/doc-scanner/android?authuser=0)
- Apple's newer Vision Swift API has `RecognizeTextRequest.supportedRecognitionLanguages` (iOS 18+). The doc snippet I reached did not show the language list, so I could not confirm Arabic from a source — [Apple developer docs](https://developer.apple.com/documentation/vision/recognizetextrequest/supportedrecognitionlanguages.md)
- Peer apps that focus on uploads accept PDFs and images. MedReport AI says "upload your medical report (PDF or image)" and supports Arabic among six languages — [App Store: MedReport AI](https://apps.apple.com/app/id6761745488). Halaty (bilingual EN/AR) says it turns "paper reports, CDs of X-rays, prescriptions, lab PDFs" into one digital health file and shares it with a revocable link — [Product Hunt: Halaty](https://www.producthunt.com/products/halaty-your-personal-health-records)
- Doctor You (Egypt) sorts uploaded documents into radiology, prescription and analysis, and uses Gemini to summarize them in Arabic and English — [Google AI competition: Doctor You](https://ai.google.dev/competition/projects/doctor-you). The developers of MediTrack (Egypt) said lab-report variability was their biggest AI challenge — [Devpost: MediTrack](https://devpost.com/software/meditrack-f0xsap)

### Inferences
- Recommended stack [background knowledge, unverified in this session]:
  - iOS: `VNDocumentCameraViewController` (VisionKit, iOS 13+) for multi-page scanning with edge detection and perspective correction. `PHPickerViewController` for photos. `UIDocumentPickerViewController` for PDF, DOCX and images from Files, iCloud Drive or Google Drive.
  - iOS share sheet: a Share Extension with an App Group container. The app is then a target when someone taps "Share" on a WhatsApp document, a Mail attachment or a file in Files.
  - Android: ML Kit `GmsDocumentScanning` (returns JPEGs and/or a PDF), the Photo Picker, `ACTION_OPEN_DOCUMENT` through the Storage Access Framework, and an `ACTION_SEND` / `ACTION_SEND_MULTIPLE` intent filter for `application/pdf`, `image/*` and DOCX MIME types so the app appears in the share sheet from WhatsApp, Gmail and Files.
- The share sheet matters most in KSA and Egypt, because many labs and clinics send results as PDFs over WhatsApp. "Share to app" from a WhatsApp chat is a zero-integration path that avoids the WhatsApp Business policy issues in section 3. It is probably the single most important intake UX after the camera.
- OCR and extraction: on-device OCR is fine for previews. Bilingual (Arabic/English) and mixed-direction layout extraction should run server-side, with a cloud OCR or multimodal LLM that supports Arabic. Google Cloud Vision and Azure AI Vision both publish language-support pages — [Google Cloud Vision languages](https://docs.cloud.google.com/vision/docs/languages); [Azure AI Vision language support](https://learn.microsoft.com/en-us/azure/ai-services/computer-vision/language-support). Under PDPL, a KSA product also has to consider where that processing happens (data residency).
- Security: uploads should go over TLS to encrypted object storage, with per-user keys or envelope encryption, file-type and size validation, and malware scanning of DOCX/PDF (macros, embedded JavaScript). Strip EXIF/GPS metadata from photos.
- Cost: the native scanners are free (OS SDKs). The cost is in storage and in server OCR/LLM extraction per page.

### Gaps
- No source fetched confirms Arabic support in Apple `VNRecognizeTextRequest` / `RecognizeDocumentsRequest` or in ML Kit on-device Text Recognition v2. My background knowledge says ML Kit v2 does not cover Arabic script and Apple added Arabic in recent iOS versions, but this is unverified. Check on a device (`supportedRecognitionLanguages`).
- No source fetched on DOCX handling or iOS Share Extension memory limits.

---

## 2. Email forwarding to a unique per-user inbound address

### Takeaway
Technically easy and cheap (Postmark, SendGrid Inbound Parse, Mailgun Routes or AWS SES receiving). It is a recognized pattern for document intake, especially for receipts. In KSA it is lower-value than WhatsApp or the share sheet, because results more often arrive by WhatsApp, SMS link or portal. The main risks are spoofing and injection of unsolicited documents. Use hard-to-guess per-user addresses, check DKIM/SPF/DMARC results, and hold mail from unknown senders in a quarantine the user must approve.

### Cited Findings
- AWS SES receiving costs about $0.10 per 1,000 emails received. It has no native webhook, so parsing must be built (S3 + Lambda) — [Mailtrap inbound API comparison](https://mailtrap.io/blog/best-inbound-email-api/); [DEV comparison SES/Mailgun/SendGrid/Postmark](https://dev.to/yaobuilds/ses-vs-mailgun-vs-sendgrid-vs-postmark-inbound-email-compared-ooi)
- SendGrid Inbound Parse is bundled with the sending plan (one listing gives Essentials at $19.95/month) and posts parsed email to a webhook. The comparison advises "secure the URL" — [Mailtrap](https://mailtrap.io/blog/best-inbound-email-api/)
- Postmark 2026 sending plans: Free covers 100 emails/month and Basic is about $15/month for 10,000. Secondary sources did not confirm a separate inbound surcharge — [superdupr Postmark pricing 2026](https://superdupr.com/blog/postmark-pricing); [Activepieces Postmark pricing guide](https://www.activepieces.com/blog/postmark-pricing-plans-costs-by-volume-2026-guide.md)
- An example of a dedicated forwarding address for records in clinical software: MediRecords' Evolve Direct accepts forwarded records at `direct@inbox.medirecords.com` — [MediRecords support](https://support.medirecords.com/hc/en-us/articles/14436811096975-Evolve-Direct-Quick-Guide)
- Fasten Health is an open-source, self-hosted record aggregator that connects to hospital, clinic and insurer accounts (FHIR/portal connections). I found no evidence that it offers an email-forwarding intake address — [Fasten docs](https://docs.fastenhealth.com); [Fasten on-prem README](https://cdn.jsdelivr.net/gh/fastenhealth/fasten-onprem@main/README.md)
- Oracle Health's patient portal has a "Send my health record" function for sending records out of the portal — [Oracle Health Patient Portal docs](https://docs.oracle.com/en/industries/health/health-patient-portal/hppug/send-my-health-record.html). A per-user inbound address could receive these.

### Inferences
- Recommended design [background knowledge, unverified here]:
  - Use a subdomain such as `in.app.com` with MX pointed at Postmark, SendGrid or SES.
  - Give each user an address like `u-<random 10-16 chars>@in.app.com` (not their name or phone number) that they can rotate.
  - The webhook stores attachments and links them to the user. Read `Authentication-Results` / DKIM / SPF / DMARC verdicts. Auto-accept only from senders the user has allowlisted, such as their own email, and send everything else to an "Inbox — review" queue. Never auto-merge content into the record.
- Spoofing: if the address is known, anyone can send to it. SPF/DKIM only prove the sending domain, not that the content is real medical data. So treat email-sourced documents as "patient-provided, unverified provenance", the same as uploads.
- Data residency: Postmark, SendGrid and Mailgun process email in the US or EU. For KSA PDPL residency, AWS SES receiving in a region close to KSA may be preferable. Whether SES inbound is available in me-central-1 (UAE) or the new KSA region is unverified.
- Comparable patterns: receipt and expense apps (Expensify `receipts@`, Dext, Concur) are the canonical per-user or per-account forwarding pattern [background knowledge, not fetched].

### Gaps
- I did not verify whether PicnicHealth, Ciitizen, Healthie or Apple Health offer email-forward intake. Apple Health has no known email intake [unverified].
- Exact Postmark inbound pricing (whether it is included in all paid tiers) was not confirmed from Postmark's own page.

---

## 3. WhatsApp (WhatsApp Business Platform / Cloud API) inbound documents

### Takeaway
Users send messages to a business for free, and the Cloud API delivers images and PDFs to a webhook. Three problems: (a) Meta's Business Messaging Policy contains a clause against using WhatsApp to "send or request any health related information"; (b) since 1 Oct 2026, every business reply beyond the free tier is billed; (c) Cloud API local storage supports UAE and Bahrain but not Saudi Arabia. Safest pattern: a WhatsApp bot that only receives documents, acknowledges them, and pushes the user into the app, or skip the Business API and rely on the OS share sheet. Get legal review of the policy clause before launch.

### Cited Findings
- Pricing model: per-message pricing since 1 July 2025, charged only for delivered business-to-user messages, by category (marketing, utility, authentication, service) and recipient market. "Meta does not charge for messages from users to businesses." — [Meta: Pricing on the WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing)
- Service messages (free-form replies inside the 24-hour customer-service window) were free from 1 Nov 2024 to 30 Sep 2026. From 1 Oct 2026 they are charged after a free tier of 1,000 per business phone number per month. In-window utility templates were free from 1 July 2025 and are charged from 1 Oct 2026 — [Meta pricing page](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing); [Twilio notice: Changes to WhatsApp pricing Oct 2026](https://support.twilio.com/hc/en-us/articles/53100480177819-Notice-Changes-to-WhatsApp-s-Pricing-October-2026)
- Sources conflict on the free-tier basis: Meta says 1,000 per business phone number, while Wati says 1,000 per WABA. I treated Meta as authoritative — [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing); [Wati](https://support.wati.io/en/articles/16954666-whatsapp-business-platform-api-pricing-changes-service-messages-and-click-to-message-ads)
- Changes on 1 Oct 2026 included marketing-rate increases for Saudi Arabia, UAE, Kuwait and "Rest of Middle East". Saudi utility and authentication rates were lowered on 1 Oct 2025. The page does not list dollar amounts, which are in rate-card files — [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing)
- Click-to-WhatsApp ad entry opens a free window of up to 7 days — [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing). SendPulse still reports 72 hours, so sources conflict — [SendPulse](https://sendpulse.com/blog/whatsapp-service-message-pricing)
- Meta Business Agent (Meta-hosted AI replies) costs $2.00 per 1M tokens, about 4–5 cents per message — [Meta pricing](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing)
- Policy: the WhatsApp Business Messaging Policy (last updated 23 Sep 2026) says: "Don't use WhatsApp for telemedicine or to send or request any health related information". "Medical and healthcare products" are a restricted category. Businesses must "secure all necessary notices, permissions, and consents" — [WhatsApp Business Messaging Policy](https://whatsappbusiness.com/policy/). A search snippet of the policy qualifies the health clause as applying where applicable law prohibits sending such data to systems that do not meet heightened requirements — [policy search result / Messente summary](https://support.messente.com/whatsapp-usage-restrictions). My fetch showed only the unqualified fragment, so whether the qualifier exists is uncertain.
- WhatsApp Business Terms say WhatsApp makes no representation that its services meet the needs of healthcare, financial or legal entities — [WhatsApp Business Terms](https://www.whatsapp.com/legal/business-terms)
- Cloud API local storage (data at rest in a chosen country) regions: APAC AU, ID, IN, JP, SG, KR; Europe DE, CH, GB; LATAM BR; MEA BH, ZA, AE; NORAM CA. Saudi Arabia is not listed. Local storage covers media (documents, images). For Cloud API, the data-in-use period (processing outside the region) is up to 60 minutes, and uploaded media stays accessible for 30 days — [Meta: Cloud API Local storage](https://developers.facebook.com/documentation/business-messaging/whatsapp/local-storage/). Without local storage, the Cloud API defaults to US storage — [360dialog local storage](https://docs.360dialog.com/docs/hub/local-storage)

### Inferences
- End-to-end encryption: with the Cloud API, Meta hosts the business endpoint, so messages are decrypted on Meta infrastructure and then passed to the webhook [background knowledge; Meta's data-privacy page covers this: https://developers.facebook.com/documentation/business-messaging/whatsapp/data-privacy-and-security]. So the "E2EE" marketing claim does not cover the business leg, and Meta acts as a processor of health data for the app. This matters for PDPL (sensitive data, cross-border transfer) and for HIPAA in the US, where Meta does not sign BAAs [unverified].
- Technical flow [background knowledge]: a webhook receives a `messages` event with `type: document|image` and a media id. A GET to `/{media-id}` returns a short-lived URL, which the app downloads with a bearer token. Users are linked to app accounts via a one-time link code or phone-number match with OTP. Ack replies are billed service messages beyond 1,000/month per number.
- Cost estimate: inbound is free. One short ack per upload costs nothing up to 1,000/month per number, then the local service rate applies (KSA rate not retrieved). This is cheap at MVP scale.
- Policy risk is the real blocker. Requesting health documents over WhatsApp arguably falls under "request any health related information". Several Gulf providers do use WhatsApp for appointment and results workflows, but I found no source on Meta enforcement against them. Consider (a) not soliciting, positioning it as "forward a file to yourself / to the app", or (b) relying mainly on the OS share sheet, where WhatsApp → share → app involves no Meta Business API.
- Residency: storing in UAE (AE) or Bahrain (BH) may satisfy GCC customers. For Saudi PDPL, a transfer outside KSA needs a lawful transfer basis, so local storage in AE does not equal KSA residency.

### Gaps
- KSA and Egypt per-message USD rates were not retrieved (they are in Meta's rate-card CSV).
- No source found on Meta enforcement of the health clause against MENA health businesses, or on whether there is a healthcare exception or approval process.
- No MENA records app found that uses WhatsApp Business API intake (the search returned none).

---

## 4. Fax (inbound e-fax)

### Takeaway
US-only relevance. In the US, provider records offices still commonly respond by fax, and the request-on-behalf model (section 5) relies on inbound e-fax. In KSA and the GCC, fax is not a meaningful patient channel. No sources were fetched on this point.

### Cited Findings
- PicnicHealth tells patients that records requests are sent "by mail, fax, online form, or in-person" and take about 10–30 days — [PicnicHealth help](https://help.picnichealth.com/en/articles/2263232)

### Inferences
- For a US version, inbound fax APIs (e.g. Twilio's former fax product was retired; current options include Documo/mFax, Phaxio/Sinch, SRFax, Notifyre) would deliver PDFs to a webhook [background knowledge, unverified; check BAA availability and pricing].
- For the GCC, deprioritize fax entirely.

### Gaps
- No search done on current e-fax API vendors, pricing or BAAs.
- No source confirming fax usage levels in Saudi hospitals.

---

## 5. Record requests on the patient's behalf (US HIPAA right of access vs Saudi PDPL)

### Takeaway
The US has a mature, enforceable path. Under HIPAA right of access, providers must respond within 30 days (+30) at a reasonable cost-based fee, and companies like Ciitizen and PicnicHealth run the process with a signed authorization or by acting as the patient's agent. Saudi Arabia has the legal basis: PDPL right of access and a copy "in a commonly used electronic format", 30-day response, and MoH patient-rights texts granting a copy of a medical report or discharge summary. There is no established third-party request-on-behalf market and no clear rule that providers must honour a company acting as agent. A signed power of attorney or authorisation is plausible but untested.

### Cited Findings
- US: the HIPAA Privacy Rule gives individuals a legally enforceable right to see and get copies of their records. Providers must act within 30 days (60 if records are off-site), and fees must be reasonable and cost-based — [HHS Right to Access guidance](https://www.hhs.gov/hipaa/for-professionals/privacy/guidance/access); [HHS for individuals](https://www.hhs.gov/hipaa/for-individuals/right-to-access/)
- PicnicHealth: "When you first sign up for PicnicHealth, you sign a HIPAA authorization form which allows us to act on your behalf in requesting your medical records". It advises patients to tell providers to expect contact — [PicnicHealth help: How will my doctor know it's OK](https://help.picnichealth.com/en/articles/2263232)
- Ciitizen (now part of Invitae / Citizen Health lineage) requests copies under the HIPAA "right of access", also pulls from patient portals, and asks other providers named in the records. It found that notes, images, pathology and genetic data are often unavailable via portals and must come from records offices — [ONC/HealthIT.gov Ciitizen deck](https://www.healthit.gov/sites/default/files/page/2020-02/LeveragingHealthITforPatientAccessCiitizen.pdf); [Ciitizen privacy policy](https://www.ciitizen.com/?p=521739); [Citizen Health FAQ](https://www.citizen.health/faq)
- Saudi PDPL Implementing Regulations (published 7 Sep 2023, enforceable 14 Sep 2024): data subjects may access their data and request a copy in a "readable and clear format" and a "commonly used electronic format" (a printed copy if feasible), subject to conditions such as not harming others' rights. Controllers must respond within 30 days. Access is described as free of charge, with exceptions — [Clyde & Co, Sep 2023](https://www.clydeco.com/en/insights/2023/09/saudi-arabia-issues-implementing-regulations); [PwC KSA PDPL series pt 2](https://pwc.com/m1/en/blogs/pdf/ksa-personal-data-protection-law-series-part-2-.pdf); [Mondaq](https://www.mondaq.com/privacy-protection/1380610/kingdom-of-saudi-arabias-new-personal-data-protection-law-and-implementing-regulationskey-obligations-responsibilities-and-rights)
- A "right to data portability" is listed among PDPL rights in a DataGuidance GDPR-PDPL comparison. Its scope was not confirmed — [DataGuidance comparison](https://www.dataguidance.com/sites/default/files/DG-gdpr-pdpl-comparison-report_0.pdf)
- SDAIA opened consultation on amendments to the Implementing Regulations on 6 Oct 2026, closing 5 Nov 2026. The amendments include changes to data-subject-rights provisions. Adoption status is unknown as of Dec 2026 — [Clyde & Co, Oct 2026](https://www.clydeco.com/en/insights/2026/10/sdaia-publishes-draft-amendments-to-the-pdpl); [Akin Gump](https://www.akingump.com/en/insights/alerts/saudi-data-and-ai-authority-proposes-amendments-to-implementing-regulations-of-the-pdpl-10-key-proposed-changes); [Reed Smith](https://www.reedsmith.com/our-insights/blogs/viewpoints/102o5at/sdaia-consults-on-extensive-amendments-to-the-saudi-pdpl-implementing-regulation/)
- MoH Patient Bill of Rights: the patient "shall have the right to obtain a report on his case, including the exact results of medical checkups". An MoH leaflet on private hospitals lists a right to a copy of the discharge report — [MoH article](https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/Blog/1429/Pages/Article-2008-7-23-001.aspx); [MoH Patient Bill of Rights PDF](https://www.moh.gov.sa/en/HealthAwareness/EducationalContent/HealthTips/Documents/Patient-Bill-of-Rights-and-Responsibilities.pdf); [MoH patients' rights in private hospitals (AR)](https://moh.gov.sa/awarenessplateform/Patientsrights/SiteAssets/Pages/001/حقوق%20المرضى%20في%20المستشفيات%20الخاصة.pdf)
- MoH privacy page: individuals may obtain an electronic copy of their personal data (PDF or similar) via 937 or the health portal, and may escalate data complaints to SDAIA — [MoH privacy](https://www.moh.gov.sa/en/portal/pages/privacy.aspx)
- A 2026 third-party legal guide says many hospitals give digital access through patient portals linked to NPHIES. This is non-official — [commoner-law.com](https://commoner-law.com/saudi/healthcare-rights/patient-consent-records)

### Inferences
- A KSA "request on behalf" service is legally plausible: the patient exercises the PDPL access right or MoH report right and authorizes the app as agent, or the app drafts the request and the patient sends it (lower legal risk). Hospitals will probably require an in-person request, a national ID / Absher-verified identity or a notarized power of attorney. Expect friction and fees for medical reports (private hospitals often charge for medical reports) [unverified].
- MVP-friendly version: generate a bilingual (AR/EN) PDPL/MoH access-request letter pre-filled for the patient to submit, and ask the hospital to email the result to the patient's per-user intake address (section 2). This avoids the app acting as legal agent.
- PDPL classes health data as sensitive data, which raises consent and transfer requirements for any intermediary [background; cross-check with the PDPL research thread].

### Gaps
- No primary Arabic text of PDPL Implementing Regulations Arts. 4–9 was read. Portability scope, and whether an agent or third party can exercise rights for the data subject, is unconfirmed.
- No evidence found of any KSA/GCC company doing records requests on patients' behalf.
- Whether the Oct 2026 SDAIA amendments were adopted is unknown.

---

## 6. Structured file imports (FHIR, C-CDA, IPS, Apple Health export, SMART Health Cards/Links, DDCC)

### Takeaway
Build importers for FHIR R4 Bundles (JSON), IPS (a FHIR document Bundle), SMART Health Cards (JWS in a QR) and SMART Health Links (`shlink:/`). Apple Health `export.xml` and C-CDA matter mainly for US and global users. In Saudi Arabia, structured patient-held artefacts are rare: Sehhaty certificates are viewed and verified in-app, and I found no evidence of SHC/SHL QR issuance by Sehhaty. Saudi Arabia does appear as a receiver in WHO's GDHCN "SMART Verifiable IPS for Pilgrimage" (Hajj) pilot. That suggests IPS + Verifiable Health Links (VHL) is the most likely future standard for the region.

### Cited Findings
- SMART Health Links (HL7 IG, current version 1.0.0; 2024Sep ballot superseded): the payload is `shlink:/` + base64url JSON with the manifest `url`, decryption `key`, optional `label` and flags. `L` = long-term, `P` = passcode required, `U` = direct single encrypted file (U must not be combined with P). The manifest URL must have at least 256 bits of entropy and be at most 128 characters — [HL7 SHC & SHL IG, links spec](https://hl7.org/fhir/uv/smart-health-cards-and-links/links-specification.html); [SMART SHL protocol](https://docs.smarthealthit.org/smart-health-links/spec); [Flexpa SHL docs](https://www.flexpa.com/docs/smart-health-links)
- SMART Health Card QR codes can only be read by apps built to consume SHCs. A plain camera cannot interpret them — [Arkansas SHC FAQ](https://Healthy.arkansas.gov/images/uploads/pdf/SMART_Health_Card_FAQs.pdf)
- WHO "SMART Verifiable IPS for Pilgrimage" (IG v2.0.3, FHIR R4, page generated 27 May 2025): Malaysian Hajj pilgrims carry an IPS in MySejahtera as a QR code over the WHO Global Digital Health Certification Network. The QR is a Verifiable Health Link (an SHL manifest with JSON and PDF) embedded in an HCERT, signed with COSE using the GDHCN key, wrapped in CWT, then base45/base64 and QR. Saudi Arabia is the receiving country (receiving app "Care Ware" EMR). The KSA team asked for a standard passcode to speed up check-in — [WHO SMART IPS Pilgrimage: Malaysia reference implementation](https://smart.who.int/ips-pilgrimage/reference-implementations-malaysia.html); [IHE VHL vs SHL](https://build.fhir.org/ig/IHE/ITI.VHL/branches/master/vhl_vs_shl.html); [WHO SMART Trust SHL payload](https://smart.who.int/trust/v1.1.5/StructureDefinition-SmartHealthLinkPayload.html)
- Saudi MoH child vaccination e-certificate: an electronic replacement for the paper card, viewable in Sehhaty. MoH press does not mention an interoperable QR format — [MoH child vaccination e-certificate](https://www.moh.gov.sa/en/eServices/Pages/Vaccination-certificate.aspx); [MoH news Feb 2023](https://www.moh.gov.sa/en/Ministry/MediaCenter/News/Pages/News-2023-02-07-001.aspx); [Arab News](https://arabnews.com/node/2241741)
- Saudi COVID-19 certificates were checked by entering the certificate number + ID number on a web page (a lookup, not a standards-based signed QR) — [ksaexpats](https://ksaexpats.com/?p=20829) (secondary source)

### Inferences
- Importer priority for KSA MVP:
  1. PDF/image (dominant).
  2. FHIR R4 JSON Bundle / IPS. Cheap to add and future-proof: NPHIES is FHIR-based [background knowledge] and Saudi is participating in the WHO IPS pilgrimage flow.
  3. SHL/VHL QR scanner. Supports the `shlink:/` decode, passcode prompt, manifest fetch and JWE decrypt.
  4. SHC (`shc:/` numeric QR → JWS, verify issuer against a trusted directory such as the VCI directory).
  5. EU DCC/HCERT (`HC1:` prefix, base45 + zlib + COSE).
  6. Apple Health export.xml (large XML of HKQuantity samples, mainly wearable data; the `clinical-records/` folder in the export holds FHIR JSON when US Health Records is connected [background, unverified]).
  7. C-CDA XML (US only).
- Security: verify signatures (SHC/HCERT) and label provenance as "verified issuer" vs "patient-provided". Treat SHL manifest URLs as bearer secrets.

### Gaps
- Could not confirm whether the current Sehhaty vaccination certificate carries a QR, or what it encodes (proprietary verification URL vs DDCC/HCERT). Saudi Arabia's EU DCC equivalence status was not checked.
- Did not verify Apple Health export.xml / clinical-records structure against Apple docs.
- No source found on Saudi patients receiving FHIR/IPS files directly.

---

## 7. Insurance portals (Bupa Arabia, Tawuniya) — what patients can download

### Takeaway
Bupa Arabia's app lists claims, approvals, benefits and "electronic health records, including prescriptions and lab reports". That makes it a possible document source the patient can export (screenshot or PDF → share sheet), but there is no API for third parties. Tawuniya was not researched successfully.

### Cited Findings
- Bupa Arabia app (iOS/Android, Arabic/English, free): users can submit claims and manage electronic health records including prescriptions and lab reports. It also has a virtual card, network search, family benefit tracking and live chat — [App Store: Bupa Arabia](https://apps.apple.com/us/app/-/id1479324240); [Bupa Arabia app page](https://bupa.com.sa/en/bupa-app)
- Claim and medical-approval tracking are app features — [Bupa Arabia (AR site)](https://bupa.com.sa/ar/Sustainability); [Bupa digital app news](https://Bupa.com.sa/en/news-detail/digital-app)
- Reimbursement claims (for care abroad) require submitting medical reports. So patients often hold those PDFs themselves — [Bupa FAQ](https://buy.bupa.com.sa/en/customer-care/faqs/page/6)

### Inferences
- The patient-driven route is "export from insurer app → share to our app". Screen-scraping or credential sharing with insurer apps would be a security and terms-of-service risk and should be avoided.
- Approvals and claims show which encounters happened. They are a useful prompt to "go get the report from hospital X", even without clinical content.

### Gaps
- Tawuniya, MedGulf and other insurer app features were not retrieved.
- Unclear whether the Bupa "lab reports" are downloadable PDFs or in-app views only.
- Sehhaty features (lab results, sick leave, medical reports download) were not confirmed by a fetched source. Sehhaty sick-leave PDFs and vaccination certificates are known patient-downloadable artefacts [background, unverified].

---

## 8. How competitors/peer apps handle intake

### Takeaway
US aggregators (Fasten, Apple Health Records, Flexpa-based apps) rely on FHIR portal connections, which do not exist for patients in KSA. US "record-retrieval" services (PicnicHealth, Ciitizen/Citizen Health) rely on HIPAA authorization + fax/mail requests. MENA consumer record apps rely almost entirely on manual upload of PDF/photo with AI summarization in Arabic/English. None found uses WhatsApp Business intake or email forwarding, which leaves room to differentiate.

### Cited Findings
- Fasten Health: open-source, self-hosted aggregator that connects to providers and insurers and lets patients share data with people they trust. Featured by CMS in its Health Tech Ecosystem pledge — [Fasten docs](https://docs.fastenhealth.com); [CMS: Fasten Health](https://www.cms.gov/initiatives/health-technology-ecosystem/overview/pledge-demo-showcase/fasten-health); [App Store: Fasten Health](https://apps.apple.com/us/app/fasten-health/id6471036301)
- PicnicHealth: signup HIPAA authorization, then the company requests records (mail/fax/online/in-person, 10–30 days) — [PicnicHealth help](https://help.picnichealth.com/en/articles/2263232)
- Ciitizen / Citizen Health: HIPAA right-of-access requests plus portal pulls — [HealthIT.gov Ciitizen](https://www.healthit.gov/sites/default/files/page/2020-02/LeveragingHealthITforPatientAccessCiitizen.pdf); [Citizen Health: How to request medical records](https://www.citizen.health/library/how-to-request-medical-records)
- MENA/Arabic consumer apps: Halaty (EN/AR, upload paper/PDF/X-ray CDs, revocable share link); MedReport AI (PDF/image upload, Arabic support); Doctor You (Egypt, Gemini, AR/EN summaries); MediTrack (Egypt) — [Halaty](https://www.producthunt.com/products/halaty-your-personal-health-records); [MedReport AI](https://apps.apple.com/app/id6761745488); [Doctor You](https://ai.google.dev/competition/projects/doctor-you); [MediTrack](https://devpost.com/software/meditrack-f0xsap)
- Saudi Arabic-AI health startups are mostly B2B: Nuxera AI ($2.5M pre-seed, hospital workflows); 21Doctors (Jordan to KSA HQ, clinician/insurer Arabic medical AI). Nala (Riyadh) says it is the first platform to give users diagnoses in Arabic — [Entrepreneur ME: Nuxera](https://mena.entrepreneur.com/?p=30864); [Entrepreneur ME: 21Doctors](https://mena.entrepreneur.com/finance/jordan-saudi-startup-21doctors-secures-funding-to-build/497053)

### Inferences
- Channel recommendation for KSA MVP, in priority order:
  1. Camera scan + file picker + share-sheet target (covers WhatsApp-delivered lab PDFs, Sehhaty/insurer PDFs, email attachments).
  2. Per-user email intake address (cheap, useful for hospitals that email reports and for the PDPL request letter flow).
  3. QR scanner for SHL/VHL/SHC/HCERT plus FHIR/IPS file import (low volume today, strategic for the future).
  4. WhatsApp Business bot only after policy and legal review, given the health clause, KSA residency gap and post-Oct-2026 billing.
  5. Assisted PDPL/MoH access-request letters (no agent role at first).
  6. Fax: US only.

### Gaps
- Vezeeta, Altibbi, Docspert, Klinik, Ada, Healthie and Sehhaty intake features were not researched in this session (budget). Background knowledge suggests Vezeeta and Altibbi are booking/teleconsult platforms with limited record intake, Ada is symptom-check only, and Healthie is a practitioner EHR with client document upload, but none of this was verified.
- Apple Health's current consumer intake (Health Records via FHIR in the US/UK/Canada; no PDF intake known) was not verified for iOS 26.
