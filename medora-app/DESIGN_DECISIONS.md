# Medora design decisions (refinement pass, 19 Dec 2026; v4 theme and v5, 20 Dec 2026; v6 and v7, 21 Dec 2026)

This pass refines the current build. It is not a new design. It keeps:
- the plain-language copy
- the warm off-white and plum palette
- the lab range bar
- the citation and source sheet
- the medical-word definitions
- the empty, not-found, urgent and draft states
- RTL mirroring

The pass changes structure, hierarchy and consistency, and fixes defects. `DESIGN.md` holds the short rules. This file records what changed and why.

The product rules do not change:
- Medora is not a doctor.
- Lab status is decided in code. A printed flag is never downgraded. Results the lab printed as critical say "contact your doctor today".
- Visit notes and briefs are drafts until ticked. A brief can't be shared or downloaded before that.
- Recording needs consent, with the script shown and the consent time logged.
- Family agreements and the consent history (text and version) stay as they are.
- Emergency words show the rule-based banner: 997/937 for Saudi Arabia, 911/988 for the US.

---

## v7. "At the kitchen table" (21 Dec 2026)

v7 rebuilds the whole app in a warm theme and follows the reference canvas "Medora warm redesign": 6 screens and a theme board. The canvas was used as a picture to match. None of its code is in the app. Where v7 and an older section disagree, this section wins.

### What did not change

- **Product rules:**
  - Medora never diagnoses or judges a result in its own words.
  - It says only what the documents say, and always shows the source.
  - A printed flag is never downgraded.
  - Drafts stay drafts until checked.
  - Recording consent is logged with the time, the words and their version. The version is now `visit-recording-2`, because the words changed.
- **Structure:** the tabs Home · Add · Records · Ask, the Add sheet, share-into-Medora, and the checks after an upload.

### Theme: one job for each colour

| Name | Light | Warm dark | Job |
|---|---|---|---|
| Table | #FBF5EC | #1A1310 | The page |
| Paper | #FFFCF8, 1 px border #EBDDCD | #251C17, border #3D3027 | Cards and lists |
| Ink | #2B211B | #F6ECE2 | Text |
| Ink soft | #5E4F44 | #CDB8A6 | Helper text |
| Terracotta | #A8482A, white text | #E8906C, text #2A140C | The one main action on each screen, the active tab |
| Apricot | #F7E1CD, text #6E3A22 | #4A2E21, text #F6CDB4 | The single most important card (the visit, the calm card, Take a photo) |
| Sage | #DDE7D3, text #3E5236 | #2C3A28, text #CBDDBE | "Checked", and the lab-range band (#A9C29C / #55704A on bars) |
| Butter | #FCEBB8, text #5C4300 | #3B3016, text #F2D98C | Drafts and the test-build strip |
| Ember | #2F231D, text #FBF1E6 | #120C09 | The recording screen only |
| Above range | #8A4410 | #F2A877 | Result above the lab's range |
| Below range | #2F5B8C | #9CC1EE | Result below the lab's range |
| Critical | #A32020 | #FF9C92 | Only lab-marked critical results, allergies and emergencies |
| Strong line | #927A68 | #8A7462 | Field borders and the selected segment (3:1) |

- **Shape:**
  - cards are radius 20 (the apricot cards 22);
  - buttons are radius 14, at least 52 px tall;
  - every touch target is at least 48 px.
- **None of these:** shadows, gradients, pill chips everywhere, floating buttons.
- **The selected segment** (Records Timeline/Medicines/Labs and the Settings choices) is a paper chip with ink text and a strong border, not terracotta, so terracotta stays the one main action.
- **Warm dark mode** follows the phone. Settings › Appearance can override it.
- **Increase Contrast** darkens the helper text and the lines.

### Type

- **Fraunces** (variable, SOFT 100) for names, headings, sheet titles and the doctor's quoted words (italic). The lab value uses Figtree.
- **Figtree** for all body text and every number, with tabular figures.
- **Arabic:** Noto Naskh Arabic for headings and quotes, IBM Plex Sans Arabic for text, line height 1.8.
  - Arabic is never italic.
  - Arabic speech is quoted with «…»; English speech with “…”.
- **Sizes:** body 17, nothing under 13. All fonts are installed in the app, with no Google Fonts requests.
- **Text size:** the app follows the phone's text size, and Settings adds up to Largest (145 %).

### Contrast (WCAG 2.2 AA: text needs 4.5:1, borders and marks 3:1)

56 pairs were checked by script (`contrast7.json`) and none fail. The main ones:

| Pair | Light | Dark |
|---|---|---|
| Ink on Table / Paper | 14.50 / 15.37 | 15.74 / 14.33 |
| Ink soft on Table / Paper | 7.24 / 7.67 | 9.61 / 8.75 |
| Ink / Ink soft on apricot | 12.43 / 6.20 | 10.57 / 6.46 |
| Text on terracotta | 5.79 (white) | 7.17 (#2A140C) |
| Terracotta text on Paper / Table / apricot | 5.66 / 5.34 / 4.58 | 6.87 / 7.55 / 5.07 |
| Apricot text on apricot | 7.25 | 8.40 |
| Sage text on sage | 6.67 | 8.39 |
| Butter text on butter | 7.85 | 9.31 |
| Above / below / critical on Paper | 7.04 / 6.85 / 7.37 | 8.47 / 8.97 / 8.29 |
| Ember text / soft text / status on Ember | 13.65 / 7.98 / 9.99 | (same screen) |
| Avatar initials on their tones (7 tones) | 5.49 to 6.98 | same tones |
| Strong line on Paper / on the segment track | 3.94 / 3.34 | 3.78 / 3.37 |

The full table is page 2 of the screenshot PDF.

### Screens

1. **Home:**
   - The family faces come first: a photo, or initials on the person's colour.
     - A ring marks whose record is open, and "Add" is at the end.
     - The row scrolls sideways when the family is big.
   - Then one plain sentence: "Tuesday is your visit with Dr. Reem."
   - Then the apricot visit card:
     - a date block, the time in words, the doctor and their field;
     - the button "Get ready for Tuesday", which becomes "Record this visit" on the day.
   - Then the "Record a visit" row and "New since your last visit": documents dated after the last visit, with how many results are outside the lab's range.
   - The Settings gear sits beside the sentence, because the canvas has no place for it.
2. **Recording:**
   - The consent screen comes first:
     - the title "First, ask Dr. Reem";
     - the sentence in English and Arabic;
     - who is in the room;
     - one button, "Everyone agreed — start recording", which logs consent and starts recording in one tap;
     - "Not today".
   - Then the Ember screen:
     - "Listening", the doctor's name and a breathing circle (still under Reduce Motion);
     - a large timer and the hint;
     - "Consent saved at 10:34 · Dr. Reem and Ahmed", and how much has been saved;
     - Pause / Carry on and Finish visit.
   - Audio is saved in 1-second chunks.
3. **After the visit:**
   - A letter: "Your visit with Dr. Reem".
   - The parts are WHY YOU WENT, WHAT DR. REEM SAID, YOUR MEDICINES (no change / new / stopped) and WHAT HAPPENS NEXT.
     - WHAT DR. REEM SAID shows the quote in Fraunces italic, with "Hear it · 2:14" when the audio and the time stamp exist.
   - Each part has "Looks right" (sage) and "Fix something", and then shows "You checked this".
   - "Save to Ahmed's record" stays locked and says "One part left to check" (or "3 parts left…").
   - A "Draft" badge at the top turns to "Saved".
4. **Lab result:**
   - The name in Fraunces, then what it measures, then a big value.
   - "Higher than the lab's range of 13 to 150", in the above-range colour.
   - The range bar with the sage band, and "Last time, on Sep 14, 2025: 702".
   - The apricot calm card, with "Ask about this on Tuesday" (it adds the question to the visit).
   - A chart over two years with the band, and "See it on your paper", which opens the page with the line highlighted.
5. **Add sheet:**
   - "Add to the record", then "This is for" with each person's face.
   - The big apricot "Take a photo of a paper".
   - Four paper tiles: A PDF or file (this includes photos from the gallery) · A link · A hospital · A visit.
   - "Got results on WhatsApp? Tap **Share**, then **Medora**." on Android. On iPhone it is the Files route, because iOS can't share into a web app.
   - The tiles become one column at Largest text.
6. **Arabic:**
   - The whole app is mirrored, and its Arabic was written in Arabic, not translated.
   - Drug names, doses, values, dates and the doctor's English words are isolated with `<bdi>`, so they read in the right order inside Arabic sentences.
   - Number scales (range bar, chart axis) stay left to right, as printed lab reports do.

### Voice

- **Lead with the next step**, and use names ("Save to Ahmed's record").
- **Removed:** "Unlock" (the lock screen now says "Open").
- **Searched for and not found:** "Verify", "Approval", "AI-powered", "Great job", "Consultation scribe", "improved", "healthy", exclamation marks and emoji. "Normal" appears only as a text-size name.
- **Out-of-range results** always show the calm card with a next step: ask about it at the next visit.

### Human touches

- **Family photos:** each person can have a photo, kept on the phone only. Initials on that person's colour are the fallback.
- **No generated illustrations.** There are three marked slots for a small hand-drawn set, each a dashed box labelled "Illustration slot · …" with `data-illustration-slot`:
  - "first time" (welcome);
  - "empty record" (Home with no documents);
  - "offline".

### Different from the canvas, and why

- **"You can lock it" became "Keep this screen open while Medora listens"** when the browser has no Wake Lock. A web page's microphone stops when the phone locks, so the canvas line would not be true.
- **"Hear it · time"** shows only when the audio is on the phone and the transcript has time stamps. The test server's transcripts have no time stamps, so the test build doesn't show it.
- **The visit audio is now kept on the phone until the letter is saved or deleted, so "Hear it" can work.** Before v7 it was dropped straight after the note was made. It is never sent anywhere except to make the note.
- **Arabic around the doctor's name is gender-neutral** ("كلام د. ريم", "تُقرأ مع د. ريم"), because the records do not say whether the doctor is a man or a woman.
- **"Photo from your phone" is folded into "A PDF or file"**, because the canvas has four tiles. The file picker takes images.
- **The Settings gear** is beside the Home sentence.

### Checked

- **Every screen:** 47 screens in each of 8 setups (English and Arabic, light and warm dark, Normal and Largest text), so 376 screenshots.
- **Recording:** 16 states in each setup (128 screenshots), including the visit-day Home, consent, listening, "what Medora hears", paused, making the note, the letter, Fix something, one part left, all checked, saved, and listening under Reduce Motion (the breathing animation is "none").
- **Lab result:** 3 views in each setup (24 screenshots).
- **The result of every shot:** 0 failed steps, 0 console errors and 0 layout problems. The script checks for sideways scrolling, clipped text, anything off screen and buttons that can't be reached.
- **Found by looking and fixed:**
  - the Arabic draft badge was clipped at Largest text;
  - the Arabic "Last time" line put the date and value in the wrong order;
  - the doctor's name broke after "د.";
  - Arabic quotes were slanted;
  - the open-record ring was clipped in Arabic;
  - masculine Arabic verbs were used for Dr. Reem.
- **Screenshots:** `Medora screens 21 Dec 2026 v7.pdf` (528 screenshots, with the contrast table).

### What the platform prevented

- **Recording with the screen locked:** a web page's microphone stops when the phone locks. Wake Lock keeps the screen on where the browser has it. Real background recording needs the native app.
- **Phone calls:** a web page is not told about a call. It only sees the microphone stop, and then shows "Recording paused", keeping what was recorded.
- **Battery** can be read in Chrome only. **Storage** is checked once, when recording starts: if less than 50 MB is free, Medora warns.
- **The phone's Bold Text setting** can't be read, so Settings has its own switch.
- **Sharing into Medora on iPhone:** iOS does not let web apps receive shares, so iPhone users get the Files route.

### Arabic lines for a native writer to check

- هذا لـ (This is for) followed by the faces. لمن هذا؟ may read better.
- صوّر ورقة · عدة صفحات تصبح مستندًا واحدًا
- تصل السجلات وحدها (A hospital: records come by themselves)
- سجّل حديث الطبيب (A visit: record the doctor)
- وصلتك النتائج على واتساب؟ اضغط مشاركة ثم ميدورا.
- أولًا، اسأل د. ريم, and the consent sentence «هل تسمح لي بتسجيل حديثنا اليوم؟ يساعدني ذلك على تذكّر ما تقوله لي.» Its تسمح and تقوله are masculine, said to the doctor. With a woman doctor it would be تسمحين / تقولينه.
- اقرأ هذا بصوت مسموع. لن يأخذ إلا لحظة.
- يحفظ ميدورا الوقت وهذه الكلمات سجلًّا لموافقتكم.
- أستمع, ضع الهاتف على الطاولة والشاشة للأعلى, and حُفظت الموافقة الساعة …
- كلام د. ريم (for "What Dr. Reem said"), يبدو صحيحًا / صحّح شيئًا, راجعت هذا, and بقي جزء واحد للمراجعة.
- احفظ في سجل أحمد, and حُفظت. أصبحت في سجل أحمد الآن.
- في المرة السابقة، يوم 14 سبتمبر 2025، كانت 702
- النتيجة خارج المعدل سبب للسؤال، وليست جوابًا وحدها. تُقرأ مع د. ريم في ضوء تاريخك الصحي كله.
- اسأل عنها يوم الثلاثاء, and الجديد منذ زيارتك الأخيرة.

### Not tested

- **A real phone:** iPhone Safari, the installed Android app, a call during recording, a locked screen, real battery and storage warnings, and the real camera.
- **"Hear it"** with real time stamps: the code path is there, but no test transcript has them.
- **Screen readers** (VoiceOver, TalkBack).
- **Increase Contrast:** checked by token values, not by screenshots.
- **The doctor's read-only page** (`doctor.html`) uses the new fonts and tokens, but it was not part of the v7 screenshot set.

---

## v6. Final design (21 Dec 2026)

v6 is the final design brief, using parts of the Stitch mock-ups (`stitch_medical_app.zip`). The Stitch layouts were used as ideas only: no code or images from the zip are in the app. Where v6 and an older section disagree, this section wins.

### What did not change

- **Product rules:**
  - Medora never diagnoses.
  - Results are judged only by the lab's own range and flags, and a printed flag is never downgraded.
  - Answers use only what the documents say and always cite them.
  - Drafts stay locked until the person checks them.
  - Consent is logged with time, wording and version.
- **Name and layout:** Medora. Tabs Home · Add · Records · Ask. The Home title is the person's name, with "Your record · 29 years ⌄" underneath. There is no greeting, no bell and no floating button.

### Visual system (warm hybrid)

| Token | Light | Dark | Use |
|---|---|---|---|
| page | #F7FAFA | #0C1719 | screen background |
| card | #FFFFFF | #142326 | cards: 1 px line, radius 16 |
| line | #E2ECEB | #26393D | card borders and dividers |
| ink | #123C46 | #E4EFEE | main text |
| ink-2 | #466167 | #A7BEC1 | secondary text |
| accent | #167C80 | #5EC3C5 | the one filled button, the active tab |
| high / low / critical | #8F4A0B / #1F5FA6 / #B42318 | #F2AE73 / #93BBF0 / #FF8F86 | the lab's own flags, always with an arrow and words |

- **Buttons:** each screen has one filled primary, and the others are outlined. Radius is 12.
- **Type:** Inter and IBM Plex Sans Arabic.
  - Body 17, secondary 15, minimum 13.
  - Dates, doses, sources and status are 15 or larger.
  - Numbers use tabular figures.
- **Badges** are used only for Processing, Retry and Needs your check.
- **Icons:** outline icons, always with a word next to them. A tinted icon square appears only to show the document type.
- **Dark mode** follows the phone, with a manual Light / Dark switch in Settings.
- **Increase Contrast** (`prefers-contrast: more`) darkens the secondary text and the borders (light ink-2 #2C474D, dark #D2E2E3).

### Contrast (WCAG 2.2 AA; text needs 4.5:1, borders and controls 3:1)

Every text pair passes 4.5:1 in both themes. The lowest text pair is white on teal (4.97:1, the primary button). The field border is a non-text control and needs 3:1: it is 3.09:1 in light and 4.24:1 in dark. Ratios use the WCAG relative-luminance formula on the token hex values.

| Theme | Text | Background | Ratio | Use |
|---|---|---|---|---|
| light | ink #123C46 | page #F7FAFA | 11.37:1 | text |
| light | ink #123C46 | card #FFFFFF | 11.93:1 | text |
| light | ink2 #466167 | page #F7FAFA | 6.32:1 | text |
| light | ink2 #466167 | card #FFFFFF | 6.63:1 | text |
| light | ink3 #4F6A70 | card #FFFFFF | 5.79:1 | text |
| light | ink2 #466167 | sand #EEF4F3 | 5.96:1 | text |
| light | ink #123C46 | sand #EEF4F3 | 10.72:1 | text |
| light | onaccent #FFFFFF | accent #167C80 | 4.97:1 | text |
| light | accentText #126A6E | card #FFFFFF | 6.34:1 | text |
| light | accentText #126A6E | page #F7FAFA | 6.04:1 | text |
| light | onTint #0E5357 | tint #E6F2F1 | 7.66:1 | text |
| light | ink #123C46 | tint #E6F2F1 | 10.41:1 | text |
| light | ink2 #466167 | tint #E6F2F1 | 5.79:1 | text |
| light | high #8F4A0B | card #FFFFFF | 6.66:1 | text |
| light | high #8F4A0B | highTint #FBF1E7 | 5.98:1 | text |
| light | low #1F5FA6 | card #FFFFFF | 6.47:1 | text |
| light | low #1F5FA6 | lowTint #EAF1F9 | 5.68:1 | text |
| light | critical #B42318 | card #FFFFFF | 6.57:1 | text |
| light | onCrit #8A1C13 | critTint #FDECEA | 8.14:1 | text |
| light | amber #7A4F12 | amberTint #FDF5E6 | 6.56:1 | text |
| light | amber #7A4F12 | card #FFFFFF | 7.11:1 | text |
| light | field #7F979B | card #FFFFFF | 3.09:1 | non-text (3:1 needed) |
| light | accent #167C80 | card #FFFFFF | 4.97:1 | text |
| dark | ink #E4EFEE | page #0C1719 | 15.52:1 | text |
| dark | ink #E4EFEE | card #142326 | 13.77:1 | text |
| dark | ink2 #A7BEC1 | page #0C1719 | 9.35:1 | text |
| dark | ink2 #A7BEC1 | card #142326 | 8.3:1 | text |
| dark | ink3 #9AB2B5 | card #142326 | 7.25:1 | text |
| dark | ink2 #A7BEC1 | sand #1B2E32 | 7.27:1 | text |
| dark | ink #E4EFEE | sand #1B2E32 | 12.05:1 | text |
| dark | onaccent #062326 | accent #5EC3C5 | 7.91:1 | text |
| dark | accentText #6FCFD1 | card #142326 | 8.88:1 | text |
| dark | accentText #6FCFD1 | page #0C1719 | 10.0:1 | text |
| dark | onTint #9BE0E1 | tint #123236 | 9.21:1 | text |
| dark | ink #E4EFEE | tint #123236 | 11.65:1 | text |
| dark | ink2 #A7BEC1 | tint #123236 | 7.02:1 | text |
| dark | high #F2AE73 | card #142326 | 8.53:1 | text |
| dark | high #F2AE73 | highTint #33240F | 7.91:1 | text |
| dark | low #93BBF0 | card #142326 | 8.17:1 | text |
| dark | low #93BBF0 | lowTint #15263A | 7.74:1 | text |
| dark | critical #FF8F86 | card #142326 | 7.34:1 | text |
| dark | onCrit #FFB3AC | critTint #3A1714 | 9.37:1 | text |
| dark | amber #F0C46E | amberTint #2F2511 | 9.2:1 | text |
| dark | amber #F0C46E | card #142326 | 9.88:1 | text |
| dark | field #6E878B | card #142326 | 4.24:1 | non-text (3:1 needed) |
| dark | accent #5EC3C5 | card #142326 | 7.77:1 | text |

### Decisions and why

1. **Record a visit starts at tap 2.**
   - On the consent screen, the person ticks who agreed. "Everyone agreed — start recording" then logs the consent and starts the microphone in the same tap.
   - A separate confirm screen would add a tap without adding safety.
2. **Recording is saved in 1-second chunks**, so a crash or a lost microphone keeps what was recorded. "Stop and make the note" sends it straight away, because this person has already agreed to send it.
3. **The visit note is checked one section at a time**, each with the transcript line it came from.
   - A single "approve all" button let people approve without reading.
   - Save is locked until every section is checked, and the note says how many parts are left.
4. **"I checked the brief" comes before any way to share it.** The doctor link:
   - lasts 7 days by default (1 / 7 / 30 can be chosen);
   - can be turned off, and shows when it was opened (device type only, no IP address);
   - is encrypted with a key that only lives in the link. The server cannot read the brief.
   - The doctor's page says "Made by the patient from their documents", so nobody mistakes it for a hospital record.
5. **Source chips open the real page with the cited line highlighted.** The answer's words can be checked against the paper in one tap.
6. **"Explain this page" is written by code, not AI.** It repeats the printed value, the lab's range and the lab's flag in fixed words ("Below the lab's range (12.0 - 15.5 g/dL)"). It cannot say "improved", "healthy" or "slightly high", because those words are not in the code. Text-only pages go to Ask, which cites the document.
7. **The words "SMART Health Link" are not shown.** The button says "Link for your doctor".
8. **AI and cross-border consents start off,** with the same neutral wording in English and Arabic. Turning them on is logged.
9. **Phone notifications are generic.** For example: "A document is ready to check", "New results are ready", "Your visit note is ready to check". The details are only inside the app.
10. **The lock is a screen gate, not encryption.** Face ID uses the phone's passkey (WebAuthn); the PIN is stored as a PBKDF2 hash. The app says what the lock does and does not protect.
11. **Results rows wrap at Largest text.** The value moves under the name rather than squeezing the name to two words a line.

### Taps (before = v5, 20 Dec; after = v6, 21 Dec; counted by scripts in English and Arabic)

| Task | Target | v5 | v6 |
|---|---|---|---|
| Record a visit (recording starts) | tap 2 | tap 4 of 7 | **tap 2** |
| Scan 2 pages | 4 + shutters | 6 + 2 shutters | **4 + 0 shutters** (camera captures by itself; you can still tap the shutter) |
| PDF | 3 + picker | 5 + picker | **3 + picker** |
| Share from WhatsApp | 3 | 3 + 2 | **3** (2 in WhatsApp, 1 in Medora) |
| Paste a link | 4 | 6 | **4** (when a link was copied; typing it adds the typing) |
| Brief, ready to give the doctor | 6 | 8 | **5 to Share or print, 6 to the QR code** |

### Checked

- **Screen tour:** 45 screens in each of 8 setups: English and Arabic, light and dark, Normal and Largest text. That is 360 screenshots.
  - After the final fixes: 0 failed steps, 0 console errors.
  - 0 layout problems: no sideways scrolling, no clipped text, nothing off screen, no button that can't be scrolled to.
- **Flows driven end to end by scripts:**
  - record a visit (with a fake microphone);
  - the note check;
  - brief → link → QR → the doctor's page → turn the link off;
  - Ask → source chip → page with highlight → Explain this page;
  - Settings → lock → offline → empty record;
  - Add with a fake camera.
- **Found by the tour and fixed:**
  - the welcome screen did not scroll at Largest text, so Next was out of reach;
  - results rows were squeezed in Arabic at Largest text.

### What the platform prevented

- **Recording with the screen locked.** A web page's microphone stops when the phone locks. Medora keeps the screen on with Wake Lock where the browser has it, and otherwise shows "Keep this screen open while recording." Real background recording needs the native app.
- **Phone calls:** a web page is not told about a call. It only sees the microphone stop, and then shows "Recording paused: the microphone was taken by a call or another app. What was recorded is kept."
- **Battery:** the battery level is readable in Chrome only. Safari shows no battery warning.
- **The phone's Bold Text setting** can't be read by a web page, so Settings has its own Bold text switch. System text size and Increase Contrast are followed.
- **Sharing from WhatsApp into Medora on iPhone:** iOS does not let web apps receive shares. It works on Android (installed app), and iPhone users get the Files route.
- **Face ID** is reached through a passkey prompt, which the phone words itself.
- **Doctor links** are held in the development server's memory, so they are lost when it restarts. Production needs a small store (the encrypted copy only).

### Not tested

- Real camera scanning of a real page, with the reading server's text recognition. The fake camera's test pages have no real text.
- A real phone: iPhone Safari, the installed Android app, WhatsApp sharing, Face ID, a phone call during a recording, and the screen locking during a recording.
- The live transcript on browsers without speech recognition (Firefox, some Android browsers).
- The paid AI path for "Explain this page" on text-only pages (no paid runs without agreed cost).
- Screen readers (VoiceOver and TalkBack). Roles and labels are set, but nobody has listened through it.
- Increase Contrast was checked by token values, not by screenshots.

---

## v5. Adding records, the tab bar, and a human-design pass (20 Dec 2026)

v5 keeps everything in v4 (section 0): the theme, the result row, the flows, the copy and the product rules. Where v5 and an older section disagree, this section wins.

### Tab bar

- Four labelled tabs: **Home · Add · Records · Ask** (Arabic, right to left: الرئيسية · أضف · السجلات · اسأل). Add sits second, so it is never next to Ask.
- Add is drawn as a 24 px pine square (radius 7) with a white plus. Its label is the same size (14 px) as the other labels, and the button is the same height. There is no floating button, raised circle or speed-dial.
- Add is not a place. It opens the Add sheet over the current screen, so it is never the active tab, and closing the sheet leaves the person exactly where they were.
- The active tab is pine, with a 3 px rule along its top. Family stays in the person switcher; Settings stays behind the profile button.

### Self-review, screen by screen

Each row answers three questions: what one thing a person comes here to do (and whether it is the most visible thing), what was removed and why, and what happens when it goes wrong.

| Screen | The one thing, and is it the most visible? | Removed, and why | When it goes wrong |
|---|---|---|---|
| Tab bar | Get to Home, Records or Ask, or add a paper. Yes: Add is the only filled mark in the bar. | The "Add to the record" button at the end of Home: the tab replaces it. | Nothing to fail. The Add sheet opens over any root screen. |
| Add sheet | Choose how the paper comes in. Yes: five full-width rows, with the owner row first. | The old three-row sheet ("Record a doctor visit" stays in Ask › More). | No owner is ever implied: the row says whose record it is, and Change is one tap away. Closing with pages waiting asks first ("Close without reading the 2 pages?"). |
| Whose document | Pick the person. Yes: the names are the only content. | Avatars: the name and relation are enough. | It can't fail. A document is never saved without an owner. |
| Pages | Check the pages, then read them. Yes: page rows first, one pine button last. | The old upload screen with its file list and MB sizes; camera file names like "image.jpg" (shown as "Photo"). | A blurred, cut-off, glaring, dark or blank photo gets one plain sentence with "Take it again". "Keep this photo" is always there, because the check can be wrong. Read stays locked, with the reason written under it, until each flagged page is retaken or kept. Remove has Undo. |
| Paste a link | Paste the link and check it. Yes. | Nothing (new). | The link is classified on the phone before anything is opened. A sign-in portal, any other site, an http link or "not a link" each get one sentence and one action. A passcode link asks for the passcode. Medora never asks for a password. |
| Error sheet | Know what happened and the one next step. Yes: title, one sentence, one button. | Codes, request ids and "error" wording. | This is the screen for when things go wrong. Back returns to where the person was. |
| Home: reading row | See that the paper is being read and carry on. Yes: the only pine-tint row on Home, at the top. | The spinner row: the row is still and says "about 1 minute" instead. | If reading fails, the row becomes "Medora couldn't read this page · Take it again", which reopens the sheet with the pages kept. |
| Home: ready to check | Open the check. Yes: first in "Needs attention", in bold. | Nothing. | The pages stay in memory until checked, saved or discarded. |
| Check | Compare each value with its page, then save. Yes: the count is the heading, the values sit beside their page photo, and Save is docked at the bottom. | The repeated "Check before saving" title, and "Printed as" when the plain name already contains it. | Nothing joins the record until Save. A value can be fixed, keeping the printed original as "You changed this from 12.9 g/dL", or removed, with "Put it back". Typed text survives closing the sheet. "Don't save this document" is confirmed in words. A likely duplicate shows a banner with "Open it". |
| Saved | Know where it went. Yes: "Saved to Ahmed's record · Lab results, Mar 15, 2026". | Nothing. | Undo for 8 seconds puts the document back into the check, not back to zero. |
| Share into Medora | Send a file from another app straight to the right record. Yes: it opens at the pages step with "For: … · Change" first. | Nothing. | Unreadable shares open the sheet as usual. On an iPhone, the tip explains the Files route instead (see below). |
| Records | Find a document. Yes. "Add" sits in the header and "Add your first document" shows when the list is empty. | The full-width "Add to the record" button under the list: the header button replaces it. | Unchanged. |
| Ask | Ask about the papers. The input is docked at the bottom, and the title follows the person ("Ask about Ahmed's record"). Titles longer than 16 characters drop to 24 px, so this one takes two lines, not three. | The empty-state heading that repeated the title (now "Ask in your own words"). | "Not found" now offers "Add a document", which opens the same sheet. |
| Connect a hospital | Find the hospital. It now says whose record ("For Yusuf's record") and saves to that person even if another record is open. | Nothing. | Unchanged. |
| Home | Unchanged, except the reading, check and failed rows, the doctor on its own line under the time, and "Add your first document" on an empty record. | The bottom Add button. | See the rows above. |
| Settings | Change a setting. Yes. | The avatar, name and document count at the top. Settings are for the whole app, so the count answered no one's question. | Unchanged. |
| Family member | Manage one person's agreement and activity. Yes. | The repeated name under the title, and the "Activity 0" counter (now "Nothing yet" or "Last: date"). | Unchanged. |
| Doctor briefs (empty), Summary (empty) | Make the first one. Yes: one button. | The grey sketch illustrations. They decorated; the sentence already says what you get. | Unchanged. |
| Record a visit | Record with consent. Yes. | The pulsing recording dot is now still. The red button and the word "Recording" carry the state. | Unchanged. |

### Share into Medora: what the platforms allow

- **Android (Chrome, and Edge or Samsung Internet), when Medora is installed to the Home screen.** The web app declares a share target in `public/manifest.webmanifest`, and `public/sw.js` receives the shared files or link. Medora then shows up in the share sheet of WhatsApp, Gmail, Files and Photos. The service worker keeps the files in this phone's cache only until the app takes them, then deletes them. It does nothing else: no caching of the app and no offline mode.
- **iPhone and iPad: not possible for a web app.** Safari and Home-screen web apps don't support share targets, so Medora can't appear in the iOS share sheet. That needs a native app with a Share Extension, for example a Capacitor wrapper. On iPhone the Add sheet's tip says "in WhatsApp or Mail, save the file to Files, then choose PDF or file" instead of the Share tip.
- **Desktop Chrome**, when installed, also lists Medora as a share target.

### Photo checks (on the phone, before anything is sent)

- The page is found against the table (Otsu threshold and row and column projections). The photo is then cropped to the page edges, and the crop is what gets sent.
- Each photo is checked for:
  - **cut off:** the paper runs off one edge while the table shows on the others, or there is writing in the outermost strip;
  - **blurred:** the variance of the Laplacian is under 90 at 480 px;
  - **glare:** more than 5% of the page is burnt-out white;
  - **too dark:** the mean of the paper is under 85;
  - **blank:** less than 0.2% of the page is ink.
- The thresholds were tuned on made-up test photos only, so "Keep this photo" is always offered.
- Other files are checked too:
  - **PDFs:** a password is detected (pdf.js `PasswordException`) and each page is drawn for the check step.
  - **All files:** the type is checked against the formats Medora can read, the size against the 25 MB limit, and a SHA-256 of the original file catches the same file added twice.

### Motion

- Only the sheet (250 ms), the fades (200 ms), the toast (200 ms) and the push between screens (240 ms) move. All of them become a 150 ms fade under Reduce Motion.
- Nothing bounces or pulses.
- The one thing that still moves by itself is the small spinner inside a button while that action runs (for example "Make the brief"). It shows that the tap was taken, and it stops under Reduce Motion. The Home reading row does not use one.

### Arabic lines for a native speaker to check

These were written in Arabic, not translated, but I am not sure of them:

- إلى سجل: أحمد (أنت), for "For: Ahmed (you)". A person reading it might expect «لـ» or «لمن».
- صوّر أوراقًا, for "Scan paper pages"; and يحدد ميدورا حواف الورقة · عدة صفحات في مستند واحد. This says "Medora finds the edges", which is accurate; the English says "Camera finds the edges", as the brief wrote it.
- تصل السجلات وحدها, for "Records arrive by themselves". تصلك السجلات تلقائيًا may read more naturally.
- اسأل عن أوراقك… (from the brief) and the title اسأل عن سجل أحمد.
- The photo checks: أسفل الصفحة مقطوع. هل تعيد التصوير؟, then ينعكس الضوء على الصفحة ويخفي بعض الكتابة, then تبدو هذه الصفحة فارغة. هل الكتابة على الوجه الآخر؟, then أبقِ هذه الصورة.
- On the check screen: مطبوعة باسم, عليها علامة L, غيّرتها من …, لا تحفظ هذا المستند and راجعها.
- On Home: نقرأ مستندًا واحدًا · … · نحو دقيقة; لا يُحفظ حتى تراجعه; and لـفاطمة (for "For Fatima").
- The errors: لا يفتح ميدورا روابط …, هذا الرابط يفتح صفحة تسجيل دخول and هذا الرابط غير آمن.

---

## 0. v4 theme, "The family file" (20 Dec 2026)

v4 replaces the visual layer described in sections 1 and 2 below. Where they disagree, this section wins. Navigation (section 3), flows, states and copy are unchanged.

### How it was decided

- **The brief asked for a study of 5–10 health-record apps** in Mobbin or Refero first. Neither tool is available in this setup, so no such study was done here. The three patterns below come from the approved reference design ("Medora redesign direction"), the NHS design system and WCAG 2.2 AA, which the brief set as the bar.
- **Pattern 1: lists, not cards.** Full-width rows separated by 1px rules, as in the NHS design system's summary lists and in phone health-record lists. Hierarchy comes from type size and weight, not boxes.
- **Pattern 2: one row shape for results.** The name, then the status as an arrow plus a word plus a colour (never colour alone, WCAG 1.4.1), then the value and unit on the end. The same row is used everywhere a result appears, so a reader learns it once.
- **Pattern 3: say why an action is locked.** The NHS design system advises against disabled buttons because people don't know why they can't press them. Medora must keep sharing locked until the check is ticked (a product rule). So the locked button looks plainly unavailable (dashed, grey), and the reason is written under it in full.

### Decisions

- **Colour has jobs.**
  - Pine is used only for the one primary action, the active tab and links. Red is used only for critical results, allergies and emergencies. Amber is used only for drafts and the test notice.
  - Above (#9A4A06) and below (#1F5FA6) are a warm and cool pair. Both pass 4.5:1 on white, and they stay distinct for red-green colour blindness.
  - Grey surface is used only for text quoted from a document, for inputs and for the user's question, so grey always means "words that are not Medora's".
- **One typeface.** Readex Pro covers Latin and Arabic with matched weights, so a bilingual screen looks like one design. Numbers are tabular so values line up in rows. Arabic gets a taller line height (1.75).
- **No elevation.** There are no shadows. Sheets and the full-screen page viewer are separated by a rule and a dimmed backdrop.
- **Result rows in answers come from the documents, not the AI text.** When an answer lists results sentence by sentence, the app matches each sentence to a result series by name and value. It then draws the row from the document data (value, unit, printed flag, range), keeps the sentence's source numbers, and drops the sentence. If the value in the sentence does not match the document's latest value, the sentence stays as written. A printed flag is never re-derived or downgraded.
- **Range bar only on the detail screen.** Lists show the status word. The bar needs width and explanation, so it appears once, on the result's own page.
- **The brief check.** The state line, then both pages, then a summary of what is on them, then the tick box right above the one primary button. Download and Open stay locked with Share, so a brief cannot leave the phone before it is checked.

### Open

- Test the screens with 3–5 real people before building more, including an older parent and a caregiver.
- Run VoiceOver and TalkBack on a phone.
- Consider redrawing the brief PDF's results table with the same row shape. This is a change to the repo's brief service, so it needs approval first.

## 1. Tokens

### Colour

| Token | Value | Use |
|---|---|---|
| paper | `#F6F3EE` | Page background. Content sits on it by default. |
| surface | `#FFFFFF` | Only for grouped tappable lists, form fields and sheets. |
| sand | `#F1EDE6` | Pressed rows, quote boxes, skeleton blocks. |
| line | `#E3DDD3` | Dividers. |
| line-strong | `#8A8378` | Field borders, range ticks (3:1 non-text). |
| ink | `#1C1A17` | Text: 16.9:1 on paper. |
| ink-2 | `#524D46` | Secondary text: 7.9:1 on paper. |
| ink-3 | `#625C54` | Lowest text tone: 6.1:1 on paper (was #6E685F, 5.0:1). |
| accent (plum) | `#6B3A6E` | Only primary buttons, selected states (radio, checkbox, switch, chosen person) and the active tab. |
| accent-tint | `#F3EBF2` | The caregiver bar, the patient's own chat message. Both are "selected person/you" states. |
| amber | text `#7A4200` on `#FCEFD9` | One amber, used only for drafts and the test-build notice. |
| high | `#8A4500` with ▲ and a word | Status: above the range. |
| low | `#1F5AA6` with ▼ and a word | Status: below the range. |
| critical | `#B3261E` | Red, used only for lab-critical results and emergencies. |

- Status is always a word plus an arrow in a muted colour. It is never colour alone.
- "Within the range" is plain ink-2 with a check. It is never green.
- Text links are **not** plum. A text action is an ink-2 semibold label with an underline, used at most once per section. Everything else becomes a row with a chevron, or a button.

### Type
- **Family.** IBM Plex Sans for Latin and IBM Plex Sans Arabic for Arabic. Their metrics match, so mixed lines (a drug name inside Arabic) keep one x-height.
- **Scale.** Four kinds of text: titles 28 / 22, body 17, secondary 15, caption 13. Nothing is under 13.
  - **28** semibold: the person's name on Home and tab titles.
  - **22** semibold: screen headlines, large values.
  - **17** regular or medium: body, row titles.
  - **15**: secondary lines.
  - **13** medium: status tags, chart axes, captions.
- **Text size.** Four sizes (Normal, Large, Larger, Largest) scale the whole screen: 1.0 / 1.15 / 1.3 / 1.45. On top of that:
  - The system text size is honoured on iOS through `font: -apple-system-body`.
  - Elsewhere the browser's default font size is honoured.
  - The two multiply.
- **Line height.** 1.5 for Latin body text, 1.7 for Arabic. Arabic never gets letter-spacing.
- **Numbers.** Values use tabular figures. A number and its unit never break apart.

### Spacing, shape, elevation
- 8pt grid. Page margin 16. Sections are 24–32 apart (`mt-7`). Rows are at least 56 tall. Touch targets are at least 48.
- Radius:
  - 12: groups and cards
  - 10: buttons and fields
  - 6: status tags
  - 20: sheet top
  - full circle: avatars only

  No pill shapes.
- No shadows, except floating things: sheets, toasts and the bottom dock.

### Motion
| What | Duration | Easing |
|---|---|---|
| Push a screen (slides from the reading side, mirrored in Arabic) | 240ms | `cubic-bezier(.05,.7,.1,1)` |
| Tab or person change | 200ms fade | standard |
| Sheet up | 250ms | enter |
| Toast | 200ms | standard |
| Press | button scales to 0.97 over 100ms; row tints | |

- Light haptic (`navigator.vibrate(10)`, Android) when consent is given and when "I checked this" is ticked.
- Reduce Motion turns every movement into a 150ms fade.
- No decorative animation. Skeletons do not shimmer; they are static blocks that fade in.

## 2. Component rules

- **Button.**
  - Primary: filled plum, 52 tall, exactly one per screen.
  - Secondary: white with a line-strong outline.
  - Danger: outline with red text, used only on detail screens behind a confirmation.
  - **Disabled primary:** faded plum (`#C9B6C8`) with white text and a not-allowed cursor. It never looks like a secondary button. It always shows its reason under it ("Tick the box above first.").
- **Row.** Title 17 (wraps to 2 lines, never cut off), secondary line 15, optional end value, chevron when it opens something. Rows sit in a white group (12 radius) only where they form a tappable list.
- **Group.** One level only. A group never sits inside a group. Read-only content (answer text, note text, lab detail) sits on the paper with dividers.
- **Section.** 17 semibold heading. At most one text action at the end of the heading.
- **Status tag.** 13 medium, 6 radius, arrow plus words: "▲ Above the lab's range".
- **Banner.** Used only for things that need action or urgency: critical result, emergency, error with retry, draft. Each has one action at most.
- **Test-build notice.** One slim amber strip (13px, 28 tall) at the top of every screen: "Test version · made-up documents only". It replaces every "made-up documents only" line in screen bodies.
- **Caregiver bar.** When the record shown is not the user's own, a plum-tint bar under the header says "You're viewing Ibrahim's record" with a "Switch" action. The user's own record shows nothing. This replaces the "Your record" chip under every title.
- **Sheet.** Slides up, has a grabber, 20 radius, holds focus, closes with Escape. Used for choices (person, languages, text size, add, ⋯ menu, sources) and confirmations.
- **Toast.** Used only for small acknowledgements and Undo. It sits **above the bottom dock**: the tab bar, the chat input or a pinned primary action. It never covers a button. "Doctor brief ready" and "Visit note ready" are no longer toasts. They are inline success lines at the top of the result screen.
- **Segmented control.** Only for 2–3 exclusive options (language, calendar, region, record filter). Four or more options become a list of radio rows in a sheet (text size).
- **Skeleton.** Grey blocks shaped like the final layout (lines of an answer, rows of a list, a page).
- **Dates and times.** Everything uses the phone's time zone:
  - "Today" is the local calendar day, not the UTC day.
  - Times saved as instants are shown in local time.
  - Calendar days (lab dates, appointment dates) are never shifted.

## 3. Navigation

Three tabs: **Home · Records · Ask**. They are labelled and use 24px icons. The active tab is plum, the others ink-2.

| Tab | Root | Reaches |
|---|---|---|
| Home | Person header and Home list | Lab results, a lab result, medicines, appointments, an appointment (and "Prepare for this visit", which starts the brief), documents, add, settings, family, a family member, notifications |
| Records | All documents (search and filter), then Lab results, Medicines, Visit notes, Doctor briefs | A document, a lab result, a visit note, a saved brief, upload, connect |
| Ask | The conversation (start screen when empty) | Record summary, Record a visit, a visit note |

The Care and Doctor brief tabs are removed:
- A brief starts from an appointment ("Prepare for this visit"), from a visit note, or from the Doctor briefs empty state.
- Saved briefs live in Records.
- The record summary and recording a visit live in Ask.

The bell is removed. What used to arrive as a notification shows on Home under **Needs attention**. The full list stays in Settings → Notifications.

Legacy notices saved with the old tab names are mapped: `care` → Ask, `brief` → Records.

## 4. Home

1. **Person header.** The name at 28px, then age, then "Switch person" (chevron) as a 48px button. The user's own avatar on the right opens Settings. "Good evening, Ahmed" is removed: it repeats the name and says nothing.
2. **Caregiver bar** when viewing someone else.
3. **Needs attention.** Shown only when there is something. Each item is one row:
   - a document being read (live status)
   - a result the lab marked critical ("Contact your doctor today")
   - an unchecked visit note or brief ("Draft: check it")
   - an appointment within 7 days ("Prepare for this visit")
4. **Allergies.** Always visible, even when empty ("None recorded in the documents"). Allergies are safety information.
5. **Latest results.** Flat rows: plain name, value with unit, status in words, and date. No range bars on Home; they live on the result screen. Up to 4 rows, then "All results".
6. **Medicines.** Up to 3 from the latest list, then "All medicines".
7. **Appointments.** The next 2, each opening the appointment screen.
8. **Documents.** The 3 most recent, then "All documents".
9. **Add to the record.** One primary button. It opens a sheet: Take a photo or choose a file · Record a doctor visit · Connect a hospital.

The test-build line in the body is removed; the strip covers it.

## 5. Screen by screen

| Screen | Keep | Remove | Change | Why |
|---|---|---|---|---|
| Welcome (3 steps) | Language, name, text size, "not a doctor" | Amber "made-up only" line (the strip shows it) | Text size: 4 radio rows (was a 4-part segment) | Segments are for 2–3 options |
| Home | Grouped lists, quiet hierarchy | Greeting, bell, priority card, range bar on Home, accent text rows | Order and parts as in §4 | Answer "what needs me" first, safety (allergies) always on screen |
| Records | Search, filters, document list | Accent text rows | Adds a first group: Lab results · Medicines · Visit notes · Doctor briefs. Document titles are clean and wrap to 2 lines | Briefs and notes are part of the record |
| Document | Values as printed, needs-check banner, page text | Repeated "not medical advice" under each block | Clean title, date once in the subtitle, delete behind a confirmation | Titles were raw labels with ISO dates |
| Lab results | Plain names, status words | Range bars in the list (kept on detail) | Flat rows like Home | The list is for finding; detail is for understanding |
| Lab result | Range bar, change since last, chart, printed name | The card around the value | Order: value (28) → status → range bar → change → trend → What this test is → From your document (quote and Open) → Every value | Read the answer, then the context, then the proof |
| Medicines | Latest list, reminders, history | Allergies duplicated here (now on Home) | Reminder is a row action; one note line | Less repetition |
| Appointments | Upcoming and past | Trash icon in the list | Rows open the appointment screen | Delete belongs on the detail screen |
| **Appointment (new)** | | | Date, time, doctor. Primary "Prepare for this visit". Delete with confirmation | Where a brief starts |
| Doctor brief: form | 3 steps, medicines tick list, options | | Starts from the appointment (reason filled in). "Both" makes an English page and an Arabic page | Never interleave languages line by line |
| Doctor brief: review questions | Keep, edit or remove each suggested question | | Unchanged | |
| Doctor brief: result | Draft state, check before share | Amber box with the checkbox inside it; "Doctor brief ready" toast | Real page previews (rendered from the PDF), one "I checked this" box right above the one primary action (Share). Download and Open are secondary. Inline success line | Check the real thing before sending it |
| Doctor briefs (in Records) | History | Inline trash and inline "I checked it" link | Row → saved brief screen (preview, check, share, delete). Empty: explanation, small static page sketch, primary "Make a doctor brief" | No voids; actions on the detail screen |
| Ask (tab root) | Answers from documents with citations, terms, not-found, urgent, simpler words | Per-answer disclaimer, med/lab safety lines on every answer, five inline action buttons, follow-up list of 3–4 | One AI notice at the top of the conversation. Answer as a short document with superscript citations. Under it: "N sources ›" and a "⋯" menu (Read aloud, Copy, Share, Save for my doctor, Report a mistake). At most one follow-up suggestion. The urgent banner is pinned at the top until dismissed. Not found has one action: Add a document | An answer is a document to read, not a chat bubble with a toolbar |
| Ask start | Example questions | | Explains what you get, a small static answer preview, then example questions; Record summary and Record a visit as rows | No empty void |
| Record summary | Sourced sentences | Card around the summary | Empty: what you will get, a static preview, one primary "Make the summary". Loading: skeleton. Done: document on the page | |
| Record a visit | Consent script, consent time, pause and resume, file option | The big "0:00" before recording; two 3-part language segments | The timer appears only while recording. "Languages: Auto" is one row that opens a sheet. One primary per state (Start → Stop → Make the visit note) | |
| Visit note | All sections, draft, transcript | Amber box at the top with the checkbox inside; trash in the header | The note first, then "I checked this note" right above the primary "Use in a doctor brief" (disabled with a reason until ticked). Delete at the bottom with a confirmation. Inline "ready" line | Read it, then confirm it |
| Settings | Everything | Access code; emergency-number segment; 4-part text-size segment | Region (Saudi Arabia / United States) sets the emergency number. Text size opens a sheet. New "Test build" section holds the access code. Notifications row | |
| AI consent sheet | The three plain statements, choose each part, consent log | **Access-code field** | Consent only. A missing code gives an error that says where to add it (Settings → Test build) | The consent sheet must not look like a login |
| Family | Members, add | Trash icons, purple Agreement/Activity links in the list | Clean list: avatar, name, relation, age, agreement status | |
| **Family member (new)** | Agreement text, consent log, activity | | View their record (primary), agreement row, activity row, remove with confirmation | Actions live on the detail screen |
| Notifications | List | | Opened from Settings; times shown in local time | |
| Upload, Connect | Steps, progress, privacy line | "Made-up only" banner in the body | Clean generated document name | |

## 6. States

Every data screen has four states:
- **Loading:** a skeleton matching the final layout. Used for the answer, the summary, the brief, medicine loading, and document reading on Home.
- **Empty:** what you will get, plus one action.
- **Error:** what happened, plus Try again.
- **Success:** the content, plus an inline "ready" line where something was just made.

## 7. Accessibility and RTL

- Every icon-only button has a label.
- The range bar reads as one sentence: "9.6 g/dL, below the lab's range of 12 to 15.5".
- Charts read every point, with an "Every value" list as the table view.
- Largest text: titles wrap, nothing is cut off, and the scroller leaves room for the tab bar and dock.
- Arabic:
  - The layout is fully mirrored.
  - A setting for digits: Western (123, the default because Saudi lab reports print them) or Arabic-Indic (١٢٣). The setting applies to dates, times and counts. Lab values always stay as printed.
  - Drug names and units are isolated with `<bdi>`.
  - Punctuation: Arabic comma "،" and the question mark "؟".

## 8. Known limits

- Haptics work on Android browsers only. iOS Safari has no vibration API.
- The bilingual brief is two server calls: an English one and an Arabic one. The server's own "both" layout puts the two languages side by side on one page, and changing it is a backend change.
- The digits setting doesn't convert numbers inside AI answer text. Those stay as the AI wrote them.
