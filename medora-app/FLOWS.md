# Medora flows (v8 build)

Every screen, how you reach it, where it leads, and its states.
Stages 1–6 built on 22 Dec 2026.

## On every screen

**Tab bar:** Home · Records · Visits · Ask. In Arabic, right to left: الرئيسية · السجلات · الزيارات · اسأل. **Add** is a round floating + above the bar (at the end side: right in English, left in Arabic) on the first screen of Home, Records and Visits; it opens the Add sheet. Changed 22 Dec 2026 at the user's request.

**On a computer** the link shows the app inside an iPhone-sized phone frame (src/frame.ts): status bar, camera notch and home bar drawn around an iframe. On a phone it opens normally. `?frame=0` turns the frame off, `?frame=1` forces it.

**Light and dark.** Settings › Reading and language › Appearance: Match this phone (default), Light, Dark. Saved on the phone. Dark tokens are in src/styles.css (`html[data-theme="dark"]`): page #2C2C2E, cards #1C1C1E, lines #3A3A3C, text #F2F2F7 / #AEAEB2, teal text #49AAA0, buttons #167C80, red buttons #B5473F. The 1-page summary stays white like paper. Preview links take `&theme=dark`; the sweep takes `CONFIGS=en:default:dark`.
- Add opens a sheet, not a page.

**Tab screens** show the header:
- "Your record" or "Ahmed's record";
- the person's name, which opens the person sheet;
- the bell, which shows a count only;
- the avatar, which opens Settings.

**Other screens** show Back.

**Someone else's record:** the bar "You're viewing Ahmed's record · Switch".

**Offline:** the bar "You're offline. Saved records still open…". Saved records keep working. Uploads wait, and recordings keep recording.

## Preview and test links

**Screen:** `?r=<screen>[:<id>]`, e.g. `r=lab:hba1c`, `r=doc:d01`, `r=visit:v1`, `r=brief:b1`, `r=family:sarah`, `r=help:judge`.

**Options:**
- `&lang=ar`, `&size=largest`, `&bold=1`, `&person=ahmed`, `&digits=arabic`, `&sheet=add|person`, `&offline=1`, `&ai=off`;
- `&seed=check|check-name|jobs|critical|visit-failed|visit-saved|brief|brief-ready|brief-both|packet|packet-ready|chats|emergency`;
- `&acct=welcome|onboarding|signin|code|setup|privacy|security|lock`, with `&expired=1` and `&otp=expired`;
- `&rec=rec|paused|call|battery|storage|offline|denied`;
- `&hosp=choose|blocked|synced|failed|expired`.

**Starting points:**
- `?demo=new` starts as a new person on the first screen.
- Any `r=` link opens the sample record (Nadia Al-Mansoor and family), signed in, starting fresh each load.

## Stage 1: Home and lab results

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Home | Home tab | next-visit summary · attention rows · allergies · Record a visit · results · documents | Nadia's record; empty record (Sarah, Ahmed) with Add a document, Record a visit; the self record without data offers the sample; jobs; critical notice |
| Person sheet | header name; Switch; "Change" in Add | switches and returns to the tab root; Add a family member | current person ticked |
| Records · Lab results / Medicines / Timeline | Records tab | lab result · medicine · document · allergies · appointments · record summary | sample strip with Remove it (Undo); search, filters, no match; jobs "Adding now"; stopped medicines |
| Lab result | result rows | Open the report (highlighted line) · Add to my questions (Undo) | value, status word + arrow, printed flag, range bar, no range printed, trend, critical |

## Stage 2: adding a document

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Add sheet | Add tab | the 5 sources; "For: X · Change" | – |
| Scan | Add › Scan | review | why the camera is needed (once); not allowed → choose a photo; live camera; photo problems (blurry, glare, dark, cut off) with Take it again / Use it anyway; pages count up, move earlier or later, delete; "Save as one document (N pages)" |
| Photo / PDF or file | Add sheet | review | why (once); opening; password PDF; unsupported; too large; empty; damaged |
| Review | after choosing | Read this document → Home with a "Reading" row | real first page, name, page count, photo problem, possible duplicate, type (Medora's guess marked) |
| Document being added | Home row, Records "Adding now" | Try again, Remove it, the sample page | uploading %, reading, waiting for a connection, failed (not set up, no connection, password, nothing readable, service) |
| Check what was read | Home row "Needs your check"; notification | Save → the document, toast "Saved to X's record" + Undo | the page pinned at the top and following the line being checked; each value: Looks right / Fix / Remove; "N left to check" keeps Save locked; name on the paper differs → confirm or choose another person |
| Paste a link | Add sheet | check | sign-in site ("download the PDF there"), not https, other site, not set up, failed |
| Connect a hospital | Add sheet | choose what to share → sign-in | search, no match; not available in this test build; first sync; connected; failed; access ended |
| Shared into Medora | Android share menu | review | – |

## Stage 3: recording a visit

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Visits tab | tab bar | Record a visit · appointments · visits | coming up / none; past visits with Needs your check, Reading, Try again |
| Ask everyone first | Record a visit (Home, Visits, appointment) | recording; "They said no" → typed notes | read-aloud sentence in English and Arabic; who the visit is with; the agreement is saved with its text, version and time |
| Recording | after agreeing | Finish visit → the visit | a live sound line under the timer (real microphone loudness: flat in silence, peaks when people speak; stops and dims when paused; no scrolling with Reduce Motion); why the microphone (once); not allowed; can't record here; recording; paused; paused for a call; screen locked or app left; low battery; phone almost full; no connection; confirm finish; iPhone note |
| Type notes | They said no; can't record | the visit | – |
| Visit | Visits list; Home row; notification | Prepare a 1-page summary | making the note; couldn't be made (Try again, Type notes instead); check each part (Looks right / Fix, play from the line's time); "1 part left to check" locks Save; saved; keep or delete the recording; delete the visit |

## Stage 4: records and Ask

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Document | Timeline, Home, result, Ask source | result · move · delete | real page with the line highlighted; sample with no picture; "What Medora read" labelled apart, with status and corrections; critical; move to another person; delete with Undo |
| Medicine | Medicines, Home supply row | Edit · Mark as stopped | dose in plain words, printed text, source, prescriber, supply, history; stop asks "Only record this if your doctor told you to stop." |
| Add / edit medicine | Medicines; Edit | – | "Added by you" |
| Allergies and conditions | Home, Records | source documents | empty; add by hand |
| Appointments / appointment / edit | Records, Visits, Home | 1-page summary · Record this visit | reminder; past date refused; delete |
| Record summary | Records | sources · 1-page summary | empty; every line with its source |
| Ask | tab bar | sources · Past questions | first open: AI-not-a-doctor note + 3 examples; looking; found with sources; not in the documents; no medicine advice; emergency banner (997/937 or 911/988) with no follow-ups; AI turned off; offline; failed; tap a word; read aloud; report a mistake |
| Past questions | Ask | – | delete one, delete all (confirm) |

## Stage 5: the 1-page summary and the doctor's page

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Set up | appointment, Home next visit, visit, record summary | Make the draft | which visit, language (English, Arabic, both), period, what to include, questions (none chosen at first, editable, add your own), note |
| Summary | after set up; Saved summaries | Print / PDF · link | DRAFT until "I checked this brief"; link: expiry 1/7/30 days, access code, QR, Send (warning about WhatsApp keeping copies), Copy, opens with time and device, Check again, Turn off; can't be made; delete |
| Your shares | Set up ("Your shares so far") | brief or packet | drafts, working links |

**Medical Share & Packet (23 Dec 2026).** The Doctor Brief is now one flow with two outputs, chosen by a switch at the top of Set up. Reached from the Home next-visit card (unchanged) and a new shortcut in the Records header.
- **Quick visit brief:** the one-page summary above, unchanged in content. Period: the last 30/90/365 days or the person's own dates (the newest reading inside the dates is shown). Links: 24 hours, 7 days (default), one opening only, or until turned off (at most 90 days).
- **Full medical packet (for the emergency room):** the cover starts with a boxed block, "First, for the emergency team": allergies, any blood thinners or insulin on the medicine list (found by name, nothing said about them), and what the person typed: implants and devices, pregnancy, blood type, emergency contact, who decides if they can't. A "From the patient" section adds past operations, usual memory and getting about, usual doctor, language and insurance. All typed fields are optional, saved to the person, and marked as from the patient. Switched-off sections say "Not included by the patient" instead of "none". Options: always attach the newest ECG and hospital discharge summaries whatever the dates (both on by default), and a wishes form the person already signed (Medora doesn't write or explain these). New document kinds: ECG, hospital discharge summary. Then a cover sheet (name, date of birth, blood type and emergency contact as the person entered them, allergies, conditions, medicines with the date prescribed, recent results, visit notes, list of documents) plus the original files of the documents in the chosen period (30/90/365 days, all, or the person's own From and To dates, both days included) and kinds (lab, imaging, visit and discharge summaries, prescriptions, other). The draft lists every document with pages and size, and says when an original isn't on the phone (listed on the cover only). After "I checked this packet": Download the packet (ZIP: cover sheet HTML + originals), Print or save as PDF (cover + page pictures), Send the files (phone share menu, with a warning that sent files can't be taken back), and a QR link (default 24 hours; max 20 MB).
- **Recipient page (doctor.html):** code, then the cover; for a packet, a list of original documents that open in place, download one by one, or Download all (ZIP). A one-opening link says it won't open again.
- **Link server (share-server.ts):** share_tokens with profile_id, packet_type, included_record_ids, expires_at, revoked_at, view_count and an open log (time, kind of device; no IP). Still ciphertext only, in memory.
- Seeds: `seed=packet` (draft), `seed=packet-ready`; tests: tools/packet_flow.py (18 checks), tools/doctor_flow.py (14).
| Doctor's page (`/doctor.html#…`) | the link | Print | enter code; wrong code; turned off; expired; gone; incomplete link; English, Arabic or both; footer "Prepared by the patient from their documents. Not checked by a clinician." |

## Stage 6: account, family and settings

| Screen | Reached from | Leads to | States |
|---|---|---|---|
| Welcome | first open | onboarding · sign in · sample record | language switch |
| Onboarding | Get started | sign in | 3 steps with dots, Skip, Back |
| Sign in | onboarding; signed out; session ended | code | email or text message; "Please sign in again" |
| Code | Send the code | setup or Home | test-build notice with the code; paste; Arabic digits accepted; wrong; expired; resend countdown; change the email or number |
| About you (1 of 3) | new account | privacy | name, birth date, where you live (sets emergency numbers), text size with preview, bold |
| Your choices (2 of 3) | – | PIN | all off; each saved with wording and time |
| PIN (3 of 3) | – | Home | choose, confirm, mismatch; Face ID or fingerprint when the device has it; Not now |
| Lock | after 5 min away with a PIN; Lock now | – | wrong PIN; Face ID; forgot PIN → sign in again |
| Settings | avatar | family · privacy · PIN · download · delete · help · test build | language, numerals, text size, bold, where you live, notifications, sample record, sign out, sign out of all devices |
| Privacy choices | Settings; Ask | – | switches; full history of choices with wording version and time |
| Download my data / Delete my account | Settings | – | file downloaded; confirm tick |
| Add a family member | person sheet, Settings | – | relation (none chosen at first); under 18 → "I am their parent or legal guardian"; adult → "They agreed" |
| Family member | Settings | open their record | agreement, activity, "They asked to stop sharing", remove (confirm) |
| Notifications | bell | the item | sorted by date; generic text; New; mark all as read |
| Help | Settings | – | 5 questions |
| Test build | Settings | – | access code (kept until the tab closes); load or remove the sample |
