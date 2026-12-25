# Changelog

## 21 December 2026: v7, "At the kitchen table"

The whole app is rebuilt in a warm theme, following the reference canvas "Medora warm redesign". The tabs, the Add sheet, share-into-Medora, the checks after an upload and the product rules all stay. The reasons, the contrast list, the platform limits, the Arabic lines to check and what was not tested are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md), section v7.

### Look

- **Theme:**
  - Table #FBF5EC page; Paper #FFFCF8 cards with a #EBDDCD border.
  - Ink #2B211B text and Ink soft #5E4F44 helper text.
  - Terracotta #A8482A for the one main action.
  - Apricot #F7E1CD for the single most important card.
  - Sage for "checked" and the lab-range band, Butter for drafts, Ember for recording.
  - Above-range #8A4410, below-range #2F5B8C, and critical #A32020 only for lab-marked critical results, allergies and emergencies.
  - 56 colour pairs were checked and all pass. Warm dark mode follows the phone.
- **Type:**
  - Fraunces (SOFT 100) for names, headings and the doctor's words.
  - Figtree for body text and every number (tabular figures).
  - Noto Naskh Arabic and IBM Plex Sans Arabic for Arabic, with taller lines.
  - Inter was removed.
- **Shape:** cards radius 20–22, buttons radius 14 and at least 52 px tall. No shadows, gradients or floating buttons.
- **The selected segment** is now a paper chip, not terracotta.
- **Tab bar:** outline icons, with the active tab in terracotta.

### Screens

- **Home:**
  - the family faces row (a ring on the open record, "Add" at the end);
  - one plain sentence about the next visit;
  - the apricot visit card ("Get ready for Tuesday", or "Record this visit" on the day);
  - the "Record a visit" row and "New since your last visit".
- **Recording:**
  - "First, ask Dr. Reem" with the sentence in English and Arabic, then one button, "Everyone agreed — start recording", and "Not today";
  - then the dark Ember screen with "Listening", a breathing circle (still under Reduce Motion), a large timer, the consent time, Pause and Finish visit.
- **After the visit:**
  - a letter, "Your visit with Dr. Reem", with WHAT DR. REEM SAID, YOUR MEDICINES and WHAT HAPPENS NEXT;
  - each part has "Looks right" / "Fix something", and then shows "You checked this";
  - "Save to Ahmed's record" stays locked until every part is checked;
  - "Hear it · time" plays the doctor's words when the audio and time stamps exist.
- **Lab result:**
  - the name, what it measures, and a big value with "Higher than the lab's range of X to Y";
  - the range bar with a sage band, and "Last time, on …";
  - a calm card with "Ask about this on Tuesday";
  - a two-year chart and "See it on your paper".
- **Add sheet:**
  - "Add to the record" and "This is for" with faces;
  - the big "Take a photo of a paper";
  - four tiles: A PDF or file · A link · A hospital · A visit;
  - the WhatsApp line.
- **Illustration slots** on the welcome screen, the empty record and the offline screen, for a hand-drawn set. Medora draws none itself.

### Words

- "Unlock" is now "Open" on the lock screen.
- The draft badge says "Draft".
- In Arabic:
  - doctors' names, drug names and numbers are isolated, so they keep their order;
  - Arabic speech uses «…»;
  - the wording around the doctor's name is gender-neutral.

### Changed behaviour

- **The visit recording stays on the phone until the letter is saved or deleted**, so "Hear it" can play it. The consent wording version is now `visit-recording-2`.

### Checked

- 47 screens × 8 setups (English and Arabic, light and dark, Normal and Largest text), every recording state × 8, and the lab result × 8: 528 screenshots in total.
- 0 failed steps, 0 console errors, 0 layout problems.
- The screenshots are in `Medora screens 21 Dec 2026 v7.pdf`.

## 21 December 2026: v6, final design

Everything from v5 stays: the four tabs (Home · Add · Records · Ask), the Home title (the person's name and "Your record · 29 years ⌄") and the product rules. The reasons, the contrast list, the platform limits and what was not tested are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md), section v6.

### Look

- **Warm hybrid theme:**
  - Page #F7FAFA, white cards with a 1 px #E2ECEB border and radius 16.
  - Teal #167C80 for the one filled button on each screen and for the active tab.
  - Navy #123C46 text, #466167 secondary text.
  - Every text colour pair passes 4.5:1 in light and dark.
- **Buttons:** one filled primary, outlined secondaries, radius 12 everywhere. The remaining 10 px radii are gone.
- **Text:** body 17, secondary 15, nothing under 13. Tab labels are now 15. Dates, doses, sources and status are 15 or larger.
- **Badges** only for Processing, Retry and Needs your check.
- **Dark mode** follows the phone. Settings › Appearance adds Match phone / Light / Dark.
- **Bold text** switch in Settings, because a web page can't read the phone's Bold Text setting.
- **Chart colours and thumbnail borders** use the theme tokens, so they change with dark mode and Increase Contrast.
- **Family photos:** add, change or remove a photo on each family member (stored at 160 px on the phone). Initials are the fallback, and every avatar colour passes 4.5:1 with white.
- **Words:**
  - The Home greeting is gone.
  - The doctor link no longer says "SMART Health Link".
  - Doses and printed frequencies are isolated, so they read correctly inside Arabic sentences.

### Record a visit

- Recording starts at tap 2:
  - tap 1 is Record a visit;
  - tap 2 is "Everyone agreed — start recording", after ticking who agreed (doctor, nurse, family).
  - The consent is logged with time, wording and version (`visit-recording-1`), and the screen shows "Consent recorded".
- **Recording screen:** large timer, live waveform, Pause, "Stop and make the note", and "Show what Medora hears" (live words where the browser supports it).
- **Kept safe:**
  - the screen stays on (Wake Lock) where the browser allows it;
  - audio is saved in 1-second chunks;
  - warnings appear for a lost microphone, the app going to the background, low battery and low storage.
- "Stop and make the note" sends the recording straight away.

### Visit note check

- The note is checked one section at a time: reason, what was said, medicines, tests, next steps. Each section has "Looks right" and "Fix" (edit in place), and shows the transcript line it came from.
- Save stays locked until every section is checked ("2 parts left to check").

### Doctor brief and sharing

- **The brief is one review screen:** reason, medicines to include, questions, language, and More options.
- **"I checked the brief"** unlocks "Give it to your doctor":
  - **Share or print**, and **Download**;
  - **Link for your doctor:** choose the language and how long it lasts (1, 7 or 30 days; 7 by default). The link comes with a QR code, Copy, Send, a list of when it was opened (device type only), "Turn off this link", "Make a new link" and earlier links.
- **The doctor's page** is read-only and one page long, in the chosen language, and says "Made by the patient from their documents".
  - The server keeps only an encrypted copy. The key is in the link itself, and is dropped from the address bar once the page opens.
  - A link that has expired or been turned off shows a plain message.

### Sources

- **Source chips** under answers and summaries open the real page with the cited line highlighted, with previous/next page.
- **"Explain this page"** writes each printed result in the lab's words, for example "Haemoglobin: 9.6 g/dL / Below the lab's range (12.0 - 15.5 g/dL). The lab marked it "L"." It is written by code, without AI. Text-only pages go to Ask.
- **Uploaded pages are kept on the phone** (IndexedDB), so "See the pages" works on your own documents. Deleting a document deletes its pages, and so does Undo.
- **60 made-up sample PDFs** are in `public/samples/`. Every page says "MADE-UP TEST DOCUMENT · NOT A REAL PATIENT".

### Adding records

- **Scan:** taps Add › Scan, then the camera captures each page automatically, with no shutter tap. Reading starts as soon as you tap "Read 2 pages".
- **PDF, photo, shared file:** reading starts as soon as you pick the file, unless a page has a problem. The check screen opens when reading is done.
- **Paste a link:** if you've copied a link, Medora finds it ("Medora found a link you copied", button "Read this link").

### Records

- Timeline / Medicines / Labs, plus an upload status group (Processing, Retry, Needs your check).
- An empty record offers "Add your first document" and "Try with a sample record".

### Settings, privacy and safety

- **Lock:** Off, Face ID or fingerprint (the phone's passkey), or a 6-digit PIN.
  - The lock comes back after 2 minutes in the background.
  - 5 wrong PINs means a 30-second wait.
- **Your data:**
  - **Export my data** downloads a JSON file. It leaves out the access code and the lock.
  - **Delete my account** turns off every doctor link, deletes the stored pages and resets the app.
- **AI and cross-border consents start off.** The toggles are always shown, the wording is the same in English and Arabic, and the history shows "Wording from <date>".
- **Phone notifications carry no health details**, for example "A document is ready to check" or "Your visit note is ready to check".
- **Offline screen:** "No internet connection", with Try again and View saved records.

### Fixes

- The Arabic Ask send button could be cut off. It now always fits.
- **The welcome screen didn't scroll,** so at Largest text the Next button was off the bottom of the screen. It now scrolls. The screen tour found this, and the tour now flags any button that can't be scrolled to.
- **Results lists at Largest text:** the value now drops under the test name when the row gets narrow, so the name, the lab's words and the date are no longer squeezed. At normal size nothing changes.
- **Other fixes:**
  - a setState during render on the brief screen;
  - doctor-link opens were counted twice in development.
- **pdfjs-dist 6.5.438.** `npm audit` shows 0 vulnerabilities.

## 20 December 2026: v5, adding records, the tab bar and a human-design pass

Everything from v4 stays: the theme, the result row, the flows, the copy and the product rules. The reasons and the self-review are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md), section v5.

### Tab bar (PART 1)

- **Four labelled tabs: Home · Add · Records · Ask.** Add is never next to Ask.
- **Add is a pine 24 px square** (radius 7) with a white plus. It has the same height and 14 px label as the other tabs. It opens the Add sheet over the current screen and is never the active tab (`components/BottomNav.tsx`).
- **The Add sheet is part of the app shell** (`components/AddFlow.tsx`, opened with `st.openAdd()`), so every screen opens the same sheet.

### Ask (PART 2)

- The name stays "Ask" (اسأل).
- **The title follows the person:** "Ask about Ahmed's record" / "اسأل عن سجل أحمد".
- **The placeholder is now** "Ask about your papers…" / "اسأل عن أوراقك…".
- The empty-state heading no longer repeats the title; it now reads "Ask in your own words".
- **Long root titles** (over 16 characters) are 24 px instead of 28 px.
- **The "not found" answer's "Add a document"** opens the Add sheet.

### Add sheet (PART 3)

- **The owner row comes first:** "For: Ahmed (you) · Change". It defaults to the open record, and Change lists the family members.
- **Five full-width rows**, each with an icon, a word label and one line:
  - Scan paper pages
  - Photo from your phone
  - PDF or file
  - Paste a link
  - Connect a hospital
- **The last line is a tip.** On Android it says "Tip: in WhatsApp or Mail, tap Share › Medora". Elsewhere it gives the Files route, because sharing into a web app isn't possible there (see below).
- **Other ways in:**
  - "Add" in the Records header;
  - "Add your first document" on an empty Records list and an empty Home;
  - "Add a document" in Ask's not-found answer.
- **Connect a hospital** now saves to the person chosen in the sheet and says so ("For Yusuf's record").
- **Removed:** the old upload screen, the old three-row Add sheet, and the "Add to the record" buttons on Home and Records. The old `upload` address, used in saved notices, now opens the sheet.

### Share into Medora (PART 4)

- **New files:** `public/manifest.webmanifest` (with `share_target`), `public/sw.js`, `src/lib/share.ts`, and new icons (`icon-192.png`, `icon-512.png`, `icon-maskable-512.png`). The favicon changed from the old teal to pine.
- **How it works:** a file or link shared into Medora is held in this phone's cache only until the app opens. The app then deletes it and opens the Add sheet at "For: … · Change" with the shared pages.
- **The service worker handles only the share POST.**
- **Where it works:** Android (installed), and desktop Chrome (installed). Not on iPhone (see "Couldn't build or test").

### After adding (PART 5)

- **Before upload (`lib/pages.ts`), all on the phone:**
  - **Photos:**
    - The page is found and cropped to its edges.
    - Each photo is checked for a cut-off edge, blur, glare, darkness and blank pages, with one plain sentence and "Take it again" / "Keep this photo".
    - Read stays locked until each flagged page is decided.
  - **Several pages:** "2 pages, one document", with move up, move down, and remove with Undo.
  - **PDFs:** pages are drawn; a password is detected.
  - **All files:** the type and size are checked. A SHA-256 notices the same file added twice: "You already added this on Dec 20, 2026 · Open it", with "Add it again anyway".
- **Reading in the background (`lib/jobs.ts`).** Home shows a still pine-tint row ("Reading 1 document · Blood test, March · 2 pages · about 1 minute · You can keep using Medora."). The person can leave the sheet and use the app.
- **Check before saving.** This is a new screen (`check` route, `CheckScreen` in `screens/add.tsx`):
  - Home lists it under "Needs attention" ("Medora found 10 results. Check them.").
  - Each value sits next to the photo of its page, and a tap enlarges the page.
  - A value can be fixed (the printed original is kept and shown as "You changed this from …", here and on the document screen) or removed ("Put it back").
  - Nothing joins the record until "Save to Ahmed's record". "Don't save this document" is confirmed in words.
  - A document with the same date and results as one already saved shows a banner with "Open it".
- **Saved.** A toast says "Saved to Ahmed's record · Lab results, Mar 15, 2026". Its Undo puts the document back into the check.
- **Errors, each with one action:**
  - PDF locked with a password
  - unsupported file type
  - damaged file
  - empty file
  - file too large
  - unreadable page
  - no connection (the pages are kept)
  - already added
  - and for links: sign-in page, another site, http link, not a link, passcode needed, expired, nothing to read.
  - A failed read stays on Home ("Medora couldn't read this page · Take it again") and reopens the sheet with its pages.
- **Links are checked on the phone before anything is opened.**
  - SMART Health Links and health cards go to `/ingest-health-link`.
  - Pre-signed links on the service's allowlisted hospital storage go to `/ingest-document`.
  - Patient portals and sign-in pages get "sign in there yourself, download the PDF, add it", and Medora never asks for a password. Any other site gets the same "download the PDF" step.
  - Nothing about the person is sent to the link's site.
- **Fix: uploads now ask the service for its v1.1 response.** The default v1 response has no printed flags and no page numbers, so uploaded documents had been losing their H/L flags. They now keep them, and the check step can place each value by its page.

### Human-design pass (PART 6)

- **Copy:** every screen was searched for marketing words, exclamation marks and emoji; none were found. The new copy follows the same rules.
- **Removed, because no one needed it:**
  - the avatar and document count at the top of Settings;
  - the repeated name, and the "Activity 0" counter, on the family member screen (it now reads "Nothing yet" or "Last: date");
  - the grey sketch illustrations on the empty Doctor briefs and Summary screens;
  - camera file names like "image.jpg" (now "Photo").
- **Motion:**
  - The recording dot no longer pulses.
  - One old v3 grey in a skeleton is now the theme's track colour.
  - Toasts can be cleared: the "Page 2 removed" toast no longer lingers after the sheet closes.
- **Sheets** now have a visible Close, and a Back for steps inside a sheet.
- **Accessibility:**
  - A disabled button is linked to its written reason (`aria-describedby`).
  - "Change" and "Take it again" have fuller screen-reader labels.
  - Each check fact sits on its own line, so mixed Arabic and Latin text doesn't strand separators.
- **Home:** the visit time and the doctor are on separate lines, so the doctor's name keeps its own direction in Arabic.

### Self-review and screenshots (PART 7)

- **Self-review:** DESIGN_DECISIONS.md, section v5, has one row per new or changed screen, plus the Arabic lines for a native speaker to check.
- **Screenshots:** `Medora screens 20 Dec 2026 v5.pdf` (53 pages, 202 screenshots) holds:
  - every Add step and every error, in English, in Arabic, and at Largest text;
  - the share-in step;
  - every other screen, in English and Arabic.
- **Real reading:** the made-up two-page lab report was read for real once, by a local server on the free Gemini key. All 10 values came back with their page and printed flag. The other runs replay that answer.

### Couldn't build or test

- **Sharing into Medora on iPhone.** iOS has no share target for web apps. It needs a native wrapper with a Share Extension.
- **Sharing on a real Android phone.** Not tried. It was tested by sending the same multipart POST the share sheet sends, in Chromium, with the service worker active. A real phone needs Medora installed to the Home screen from an https address. The quick-tunnel address changes on every restart, which breaks an installed copy.
- **A live camera with an edge overlay.** A web file input can't draw on the camera. Medora finds the page after the photo and crops it straight, with no perspective correction. A true scanner needs a custom camera (getUserMedia) or a native scanner (VisionKit, ML Kit).
- **Photo checks on real phone photos.** The thresholds were tuned on 8 made-up test photos. They need checking against real photos; "Keep this photo" covers wrong calls.
- **Links, end to end.** Not tested: a real SMART Health Link (it needs a live link server) and an allowlisted storage link. Only the on-phone checks and their error screens were tested.
- **Reading after the app is closed.** Pages are kept in memory on purpose, so nothing is stored before the check. If the tab or app is closed while reading, the job is lost. There is no server job queue or push notification.
- **The unreadable-page state** was tested with a mocked service answer for a blank page.
- **The shared test server reads uploads with the mock model.** `start_integration.sh` doesn't set `LLM_PROVIDER`, so on the phone tunnel every upload comes back empty and shows "couldn't read". Real reading was tested on a separate local server (port 8001).
- **VoiceOver or TalkBack on a phone.** Not run. The accessibility tree was checked in Chromium, and Largest text was checked in screenshots.
- **Arabic** has not been reviewed by a native speaker (lines listed in DESIGN_DECISIONS.md).

## 20 December 2026: v4 follow-ups

- **Answers: rows from the documents, not from the text.**
  - The app no longer reads result rows out of the answer's sentences; that code is gone.
  - It shows the answer's `blocks` from the server: text, result rows and "couldn't confirm" notes. Each row's value, unit, printed flag, range and date come from the document's extraction, with its source number.
  - A row opens the result's page, or its source when the result has no page here.
  - A `kind: "unconfirmed"` block shows "Medora couldn't confirm this value — open the document" with an "Open the document" link to its source.
  - Answers without blocks (urgent, not found, chart, summary) show their text as before.
  - The server side is repo branch `answer-result-rows` (D144).
- **Brief PDF.** The PDF now uses the app's test names (with the printed name under each) and adds "↑ Above the lab's range" or "↓ Below the lab's range" next to a printed H or L, on the English and the Arabic page. This is repo branch `brief-status-names` (D145).
- **Screenshots.** The AI screenshots were retaken against the new server, and `Medora screens 20 Dec 2026 v4.pdf` was rebuilt (31 pages, 120 screenshots).

## 20 December 2026: v4 theme, "The family file"

This replaces the look only. Navigation, flows, states and copy from v2 and v3 stay. So do the product rules: Medora never diagnoses, reports only what the documents say, always cites, never downgrades a printed flag, keeps drafts locked until the patient ticks the check, and logs consent. The reasons are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md), section 0.

### Theme

- **Colour.** The beige paper and plum are gone. Every token name was kept, with new values:
  - paper #FFFFFF, ink #14201B, ink soft #4A5752, rule #DDE3E0, row rule #EDF1EF
  - surface #F3F5F4, used only for quoted document text, inputs and the user's question
  - pine #1D5C4B, used only for the primary action, the active tab and links; pine tint #E6F0EC for the caregiver bar and the lab range band
  - below #1F5FA6, above #9A4A06, critical #B42318 (critical results, allergies and emergencies only)
  - draft and test amber #FFF4DB with #5C3F00 text
  - The `accent-off`, `shadow-1` and `shadow-float` tokens were removed.
- **Type.** Readex Pro (one family for Latin and Arabic) replaces IBM Plex Sans and IBM Plex Sans Arabic. Numbers are tabular everywhere. Arabic line height is 1.75. The scale is value 48/600, title 28/600, section 20/600, body 17/400, meta 15/400, minimum 13. All four in-app text sizes and the phone's text size scale every style.
- **Layout.**
  - There are no cards: lists are full-width rows with 1px rules, and sections have a rule above a 20px title.
  - Margins are 20px. Rows are at least 64px high and touch targets at least 44px.
  - Buttons and fields have a radius of 10.
  - There are no shadows, gradients, glows or pills anywhere: sheets, toasts and the phone frame included.
- **Buttons.**
  - Primary is filled pine, and there is at most one per screen. Secondary is outlined.
  - Disabled is a dashed grey border on a grey fill, with the reason written underneath.
  - Links are pine, weight 500, with no underline.

### Signature element: the result row

- **`ResultLine`** (in `components/ui.tsx`) shows the name, then the status (arrow, word and colour), then the value and unit, with a chevron.
- **Where it appears:** Home, the lab list, the document screen, a lab's "Every value" list and AI answers.
- **Status** is now text (`StatusChip` draws "↑ Above the lab's range" in the status colour) instead of a tinted chip.
- **The range bar** is drawn again: a 4px track, the lab's range as a 10px band, and a 20px dot with a white border and a ring in the status colour. It appears only on the lab detail screen.

### Screens

- **Header.** The person's name is the title, with a "Your record · 29 years ⌄" switcher under it and a round Settings button. There is no greeting, bell or avatar.
- **Caregiver bar.** It is pine tint: "You are managing **Ibrahim**'s record · Switch".
- **Home.**
  - The next visit appears as a large date block ("Next visit · in 2 days", the date at 30px, the time and doctor) with "Prepare for this visit".
  - The allergy row has a red warning icon.
  - "Latest results" shows result rows and "All 6 results ›".
  - Then come Medicines, Appointments and Documents, each with a pine "All …" row. "Add to the record" is outlined when the visit button is on the screen.
- **Tab bar.** It is white with a top rule. The active tab is pine with a 3px pine bar on top. Labels are 14px.
- **Lab result.**
  - The subtitle is "printed name · date".
  - The value is 48px, with the status line "↑ Above the lab's range of 13 – 150" under it.
  - "From your document" is a grey quote box in monospace with the document, the page and "Open".
  - The chart is recoloured (ink line, pine-tint band). Its axis no longer drops below 0 when every value is positive.
- **Ask.**
  - The header has an outlined "New question" button (it was "New chat").
  - The notice is one line: "Medora's AI (not a person) answers only from Ahmed's 12 documents, with sources. It is not a doctor."
  - Answers that list results one sentence each ("Your laboratory report of 15 March 2026 shows Ferritin of 610 ng/mL…") now show result rows built from the documents, with their source numbers. Three are shown, then "Show all N results". The source numbers in a row are plain text, not buttons inside the row button. Tapping the row opens the result, which shows the line from the document. This works for bullets and for plain sentences, and for both British and US spellings. Text that is not a result is left as written.
  - "N sources" is a pine link. Read aloud and ⋯ are round 44px outlined buttons; Read aloud moved out of the ⋯ menu.
  - The microphone button is filled pine. The disabled send button is grey.
  - The empty Ask screen no longer scrolls to the bottom when it opens, which used to hide the notice.
- **Doctor brief (check and share).**
  - A state line with a dot: "Draft · not checked yet" (amber) or "Checked by you" (pine).
  - "Medora made this from your documents. Read both pages before you give it to Dr. …" names the visit's doctor.
  - The pages are two thumbnails ("English page / Tap to read"). A tap opens the page full screen, with Close.
  - "On these pages" gives counts: "2 medicines, 6 recent results, 2 allergies and conditions, 3 questions for the doctor." New briefs save the counts.
  - Next comes the tick box: "I read both pages. The medicines, results and questions are right." Then "Share or print the brief", which stays locked until ticked. The reason says so: "Tick the box first. Sharing, printing and download stay locked until you do." Download and Open PDF stay locked too.
  - The tick can be undone on a saved brief.
- **Test strip.** It now reads "Test build · use made-up documents only". At the largest text sizes it wraps to two lines, and screens start below it, measured at run time.
- **Other.**
  - Sheets have a 12px top radius, a rule and no shadow.
  - Toasts have no shadow.
  - Avatar colours lost the plum.
  - The Segmented control shows the chosen option as white with a ring.
  - Switches have no knob shadow.

### Not changed

- **Brief PDF.** The PDF made by the brief service (`services/brief/brief/pdf.py` in the repo) was already black and grey, with no beige or plum. Its tables were not redrawn as result rows; that would be a repo pull request.

### Checked

- `npx tsc -b` passes. `npx oxlint src` shows warnings only, the same ones as before. `npm run build` passes.
- Every screen was walked in English and Arabic (RTL) with no failed steps and no console errors. Home and a lab result were also walked at Largest text.
- The AI flows were run (answers, summary, visit note, brief) against the test server with made-up documents and the free model. Every call returned 200.
- VoiceOver and TalkBack were **not** run, because there is no phone in this setup. Instead, the browser's accessibility tree was checked for an answer with result rows. Each row is one button that reads its name, status, date, value and source. "Show all 6 results", "2 sources", "Read aloud" and "More actions" have names. The arrows are hidden from screen readers. Thumbnails are labelled "English page. Tap to read" in the code; with no AI run, this was not checked in the tree.
- Contrast on white: above 6.3:1, below 6.5:1, critical 6.6:1, pine 7.8:1, ink soft 7.6:1, amber text on its tint 8.9:1, chevrons 3.1:1 (graphics need 3:1).
- Screenshots: `Medora screens 20 Dec 2026 v4.pdf` (31 pages, 120 screenshots).

## 20 December 2026: refinement pass

This pass refines the redesign. It does not start it again. It keeps the plain-language copy, the warm paper and plum palette, the range bar, the citations and source sheet, the medical-word definitions, the empty, not-found, urgent and draft states, and RTL mirroring. The reasons behind each change are in [DESIGN_DECISIONS.md](DESIGN_DECISIONS.md).

### Defects fixed (step 1)

- **Timezone.** Dates and times now use the phone's timezone everywhere. `localDay()` and `addDays()` in `lib/derive.ts` replace `toISOString().slice(0,10)`, which gave the UTC day: in Riyadh, after 9 pm, "today" was tomorrow. Seed notices are stored in local time; one stored as 07:30 UTC used to show as 2:30 AM.
- **Toasts covered buttons.** A toast now sits above the bottom bar of the screen, measured by `useDock`, or above the tab bar. "Ready" messages for answers, visit notes and briefs became a line on the page instead of a toast.
- **Disabled primary looked like a secondary.** A disabled primary is now pale plum (`accent-off`) with white text, and it shows the reason underneath, for example "Tick the box above first."
- **Access code in the AI consent sheet.** It was removed from the sheet. It is now in Settings → Test build. When the code is missing or wrong, the error message says where to add it.
- **"0:00" timer.** The timer appears only while recording, in the red bar.
- **Inline trash icons.** They were removed from the appointment and family lists. Delete is now on the detail screen, behind a confirmation, with an undo.
- **Screen jumped when typing.** Focusing the Ask box scrolled the whole phone frame, which cut off the top of the screen. The frame now uses `overflow: clip`.
- **Citation numbers ran together.** "45" now reads "4,5".
- **Urgent banner.** The dismiss button no longer covers the heading.
- **Document titles.** File names and repeated dates are gone. `cleanTitle()` gives the kind and the place (for example "Haematology clinic labs"). The date appears once, in the subtitle. Titles wrap to two lines.

### Design system (step 2)

- **Colour.**
  - Plum is used only for the primary button, selected states and the active tab.
  - Red is used only for critical results and emergencies.
  - One amber is used for drafts and the test notice.
  - The teal avatar colours were replaced.
- **Type.** The sizes are 28, 22, 17, 15 and 13; nothing is smaller than 13. Off-scale sizes (14, 16, 18, 19, 20, 26 and 30) were moved to the nearest step. On iOS the body font follows the phone's text size (`-apple-system-body`). The phone's text size also multiplies the in-app text size.
- **Shape.** Groups have a radius of 12, buttons 10 and tags 6. There are no pills. Circles remain only for avatars, switches and dots.
- **Containers.** Nothing is nested. Detail screens are sections on the page, separated by dividers. Grouped white lists are used only for tappable rows.
- **Actions.**
  - Each screen has one primary action.
  - Text links are ink, semibold and underlined, not plum.
  - Every touch target is at least 48 px.
- **Segmented controls.** They are used only for 2 or 3 options. Text size (4 options) is a row that opens a list.
- **Disclaimers.**
  - One slim test-build strip under the status bar, on every screen: "Test version · made-up documents only".
  - The "made-up documents only" banners and lines on individual screens were removed.
  - Each medical disclaimer is shown once.

### Navigation (step 3)

- **Tabs.** There are three tabs: **Home · Records · Ask**.
  - The Care tab became Ask.
  - The Doctor brief tab was removed: a brief starts from an appointment ("Prepare for this visit"), and saved briefs are in Records.
  - Old saved tab names ('care', 'brief') still open the right place.
- **Header.** The greeting and the bell were removed. The person header shows the name (28), then "relation · age · Switch person ⌄". The user's avatar on the right opens Settings.
- **Caregiver bar.** On someone else's record a tinted bar reads "You're viewing Ibrahim's record", with a Switch link.

### Screens

**Home**
- **Order.** Needs attention → Allergies (always shown, "None recorded" when empty) → Latest results (flat rows plus "All results") → Medicines → Appointments → Documents (3 plus "All documents") → one primary, "Add to the record".
- **Needs attention.** It lists:
  - a document being read
  - critical results ("Contact your doctor today")
  - visit notes and briefs not yet checked
  - appointments in the next 7 days ("Prepare for this visit")
- **Add sheet.** "Add to the record" opens one sheet with three choices: photo or file, record a doctor visit, or connect a hospital.

**Records**
- **Groups.** Lab results, Medicines, Visit notes and Doctor briefs are in one group.
- **Documents.** "Documents (N)" has search and a filter (All / Labs / Other). There is one primary, "Add to the record".
- **Document screen.** Sections on the page, the needs-check note once, and delete at the end with confirmation and undo.

**Lab result**
- **Order.** The value (28) → status → critical note when critical → range bar → "Since last time" → "Over time" chart → "What this test is" with the printed name → "From your document" excerpt with "Open the document" → every value.
- **Range bar for screen readers.** The bar reads as one sentence, for example "9.6 g/dL, below the lab's range of 12 to 15.5".

**Medicines**
- A divider list with a "Remind me" link and the reminder time. Earlier lists appear as rows.

**Appointments**
- **List.** Rows open the appointment. "Add" is in the header. Save stays disabled, with a reason, until the form is complete.
- **New appointment screen.** The date (22), time and doctor, then "Before the visit", then the one primary, "Prepare for this visit". It also shows the linked brief, and delete behind a confirmation.

**Ask** (was Care → Ask about the record)
- **Answers.** An answer reads like a short document: a 17 px lead sentence and superscript citation numbers. It ends with "N sources ›", which opens the source sheet, and a "⋯" menu (Read aloud, Copy, Share, Save question, Report a mistake). It offers at most one follow-up.
- **Notices.**
  - The AI notice shows once.
  - The urgent banner stays pinned until it is dismissed.
  - "Not found" has one action, Add a document.
- **Empty state.** It explains what you get, shows a static answer preview, lists example questions, and links to "Also in Ask": Summary and Record a visit.
- **Loading.** A skeleton replaces the spinner while the answer is written.

**Summary of the record**
- **Before.** An empty state with a static preview and one primary, "Make the summary".
- **After.** The result on the page, with sources, read aloud, one disclaimer and "Make it again".

**Record a visit**
- **Consent.** The consent script in a quote, then the checkbox. The time of consent is logged.
- **Languages.** A single "Languages: Auto" row opens a sheet with two 3-option controls.
- **Recording bar.** The red bar appears only while recording, with pause and resume.
- **Bottom bar.** It holds one primary for each state: Start (disabled with a reason), Stop, then Make the visit note.

**Visit note**
- A "ready" line on the page, the draft line, and sections on the page.
- At the end, "I checked this note…" sits right above the primary "Use in a doctor brief", which stays disabled until the note is checked. Delete is behind a confirmation.

**Doctor brief** (new flow, from an appointment)
- **Step 1.** The reason is filled in from the appointment, and the steps say which visit the brief is for. The progress bar is ink, not plum.
- **Steps 2 and 3.** Medicines, then questions. Options are folded under "More options".
- **Suggested questions.** Keep, edit or remove each one, then the primary "Approve and make the brief".
- **Final brief.**
  - **Pages first.** The real PDF pages are rendered on the screen (pdf.js) before anything else.
  - **Bilingual.** A brief in both languages is made as an English brief and an Arabic brief, so you get two separate pages, never interleaved.
  - **Checking.** "I checked the brief and it is right" sits right above the one primary, Share. Share, Download and Open PDF stay disabled until it is ticked.
- **Saved briefs.** They are in Records → Doctor briefs, with Draft or Checked tags. When there are none, an empty state shows a page sketch.

**Settings**
- **Header.** The avatar header has no card.
- **Display.**
  - Language: a 2-option control.
  - Numbers: 123 or ١٢٣, shown in Arabic only.
  - Text size: a row that opens a sheet, with each option shown at its own size.
  - Dates: a row that opens a sheet.
  - Region: Saudi Arabia or United States, with the emergency numbers under it (997 · 937, or 911 · 988).
- **Reminders.** Includes a Notifications row (replacing the bell).
- **AI and privacy.** Simple words, the three consent switches, and a consent-history row that opens the logged wording and version.
- **People and hospitals.** Rows for Family members and Connected hospitals.
- **Test build.** The test-build note, the access code, and "Show the welcome again".
- **Reset app data.** At the end, behind a confirmation.

**Family**
- **List.** A clean list: avatar, name, relation, age, and agreement status. No icons to act on.
- **Add.** One primary, "Add a family member"; the form is inline and its Save is disabled with a reason.
- **Member screen (new).**
  - The agreement row opens the wording; recording it logs the time.
  - The activity row opens the log.
  - "View their record" is the primary.
  - "Remove from Medora" sits behind a confirmation, with an undo.

**Notifications**
- Flat rows: unread items are bold with "New ·", and times are in local time. The dot was removed, and "Mark all read" is a text link.

**Add a document / Connect a hospital**
- **Add a document.**
  - Clean automatic names (no date, no file name).
  - "Adding to" with a Change link.
  - The test banner and the duplicate "Connect a hospital" section were removed.
  - The upload steps sit on the page, not in a card.
- **Connect a hospital.** The "test patients" tag uses the draft amber.

**Welcome**
- Text size is a list; each option is shown at its size.
- The size steps are now 1, 1.15, 1.3 and 1.45.
- The test line was removed; the strip covers it.

### States and motion (step 5)

- **States.** Skeletons for answers, summaries, briefs and the medicines list. Empty states with a preview and one action. Errors with Try again. Success shown as a line on the page.
- **Motion.** Sheets take 250 ms, fades 200 ms and pushes 240 ms (mirrored in Arabic). With Reduce Motion on, everything becomes a 150 ms fade.
- **Haptics.** A light haptic when a checkbox is ticked.

### Accessibility (step 6)

- **Largest text.** Checked on Home, Lab result and Settings at Largest; the person header now wraps cleanly.
- **Screen readers.**
  - The range bar and the trend chart have sentence labels.
  - The sheet scrim is skipped by the keyboard.
- **Arabic.**
  - Arabic numerals follow the Numbers setting, including Hijri dates.
  - Drug and document names are isolated with `<bdi>`.

### Removed

- The Care and Doctor brief tabs, the bell, the greeting, and the `TabScreen` and `SectionHeader` components.
- The access code in the AI consent sheet.
- The inline trash icons, and the test banners on individual screens.
