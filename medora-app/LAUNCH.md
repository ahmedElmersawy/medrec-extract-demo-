# Medora app: launch checklist (22 December 2026)

## Done in the launch pass

- **Preview links can no longer touch real data.** Links such as `?r=home&seed=check` used to load the sample record and save it over the record already on the phone, skipping the PIN lock. Now:
  - a page opened from a preview link saves nothing;
  - a release build (`VITE_RELEASE=1 npm run build`) ignores preview links completely.
  - Code: `src/lib/preview.ts`.
- **Sharing into Medora (Android) now works.** The service worker in `public/sw.js` was never registered; `src/main.tsx` now registers it.
- **Crash screen.** If a screen fails, the person sees "Something went wrong on this screen" and "Open Medora again", not a blank page (`src/Crash.tsx`). Nothing is sent anywhere.
- **Icons and install details** now use the current teal:
  - app icons 192, 512 and maskable 512;
  - an Apple touch icon 180;
  - the favicon;
  - theme colour #F7FAFA;
  - a description, the Apple home-screen title, and no referrer sent to other sites.
- **Accessibility (axe-core, WCAG 2.2 A and AA):**
  - every screen has a main heading;
  - the scrolling page picture on the check screen can be reached by keyboard;
  - the Ask box is a named form;
  - button names start with their visible words.
  - `AXE=1 tools/stages.py` runs these checks on every screen.
- **Leftover fonts from v7 removed** from the packages.
- **Phone frame on computers** (`src/frame.ts`). The page fills the frame's safe areas through `--sat` and `--sab`.

## Release build

```bash
VITE_RELEASE=1 npm run build      # dist/: index.html (app), doctor.html (doctor's page)
```

The output is static files. Host them on any HTTPS static host with these headers:

| Header | Value |
|---|---|
| `Content-Security-Policy` | `default-src 'self'; img-src 'self' blob: data:; media-src 'self' blob:; connect-src 'self' <backend origin>; worker-src 'self' blob:; frame-ancestors 'self'` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(self), microphone=(self), geolocation=()` |
| `X-Content-Type-Options` | `nosniff` |
| `Cache-Control` | `no-cache` for `index.html`, `doctor.html` and `sw.js`; `max-age=31536000, immutable` for `/assets/*` |

`doctor.html` already asks search engines not to index it.

## Must be built before launch (backend, not the app)

| What | Why | Today in the test build |
|---|---|---|
| Accounts and sign-in (email or text-message codes) | Real people need real accounts | The code screen shows the test code 246810 |
| Document and record storage, sync between phones | The record must survive a lost phone | Kept on the phone only (localStorage, IndexedDB) |
| The app talks to the backend, the backend to the AI services | The internal key must never be on a phone | The tester types the access code in Settings › Test build |
| Doctor-link storage | Links must survive restarts and expire on time | Kept in the dev server's memory (`share-server.ts`) |
| Push notifications | Reminders when the app is closed | Reminders only while the app is open |
| Hospital vendor registrations and a signing key | Hospital sign-in | "Not available in this test build" |

When these exist, take out the test-only parts: Settings › Test build, the shown sign-in code, and the "Test build" wording.

## Must be done by people before launch

- Native Arabic review of every line (`ARABIC_REVIEW.md`: 116 interface words, 859 other lines).
- Doctors' review of the fixed sentences (emergency, no-advice, not found, the brief).
- Legal:
  - privacy notice and consent wording (PDPL in Saudi Arabia, HIPAA and state laws in the US);
  - SFDA and FDA classification;
  - the legal basis for processing outside the region.
- Testing with real people (older adults, caregivers), and with VoiceOver and TalkBack on real phones.
- Real-phone tests:
  - camera;
  - microphone and a phone call during recording;
  - screen lock on iPhone;
  - Android sharing;
  - Face ID and fingerprint.
- The chart line colour: #49AAA0 is 2.78:1 against white. #3C958C reaches 3:1.
