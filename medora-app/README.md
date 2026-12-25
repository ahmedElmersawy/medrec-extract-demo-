# Medora: the app

The patient app: React 19, TypeScript and Vite, styled with Tailwind CSS v4, in English and Arabic (right to left),
light and dark, and normal to largest text. Every screen of the approved design (stages 1 to 6) is built.

**It is a working prototype.** It keeps everything on the phone (localStorage and IndexedDB) and calls the AI
services through the test server. The backend team replaces that with the backend API: see
[docs/INTEGRATION.md](../docs/INTEGRATION.md) and handover document 12 (in Teams, Implementation › Handover),
section 6.

## Run it

```bash
cd medora-app
npm ci                 # Node 22 or newer
npm run dev            # http://127.0.0.1:5173
```

The screens work without the AI services: try the preview links, for example
`http://127.0.0.1:5173/?r=timeline&seed=sample`. Every link that starts `?r=` opens the made-up sample family and
saves nothing.

**With the AI features** (reading documents, Ask, visit notes, hospital sign-in), run the ingestion service's team
test server on port 8001, from the repository root:

```bash
cd services/ingestion
LLM_PROVIDER=gemini TEXT_MODEL=gemini-3.5-flash-lite VISION_MODEL=gemini-3.5-flash-lite DEMO_PAGE=true \
SCRIBE_APPROACH=A SCRIBE_AUDIO_PROVIDER=gemini SCRIBE_AUDIO_MODEL=gemini-3.5-flash-lite \
ASSISTANT_LLM_PROVIDER=gemini ASSISTANT_LLM_MODEL=gemini-3.5-flash-lite ASSISTANT_EMBED_PROVIDER=gemini \
GEMINI_API_KEY=... INTERNAL_API_KEY=... \
PYTHONPATH=.:../.. uv run uvicorn app.main:app --host 127.0.0.1 --port 8001
```

The app reaches it at `/svc` (the Vite proxy in `vite.config.ts`). In the app, type the same `INTERNAL_API_KEY`
when it asks for the access code. Use made-up documents only: the free Gemini key is for made-up data.

## Check it

```bash
npm run build          # type check (tsc -b) and production build into dist/
npm run lint           # oxlint
```

The end-to-end checks in `tools/` drive the running app with Playwright (`pip install playwright`, then
`playwright install chromium`):

| Script | What it checks |
|---|---|
| `tools/stages.py` | Every screen in English and Arabic, light and dark, normal and largest text; axe accessibility checks |
| `tools/doctor_flow.py OUTDIR` | Visit brief: make, check, share a link, open it as the doctor, turn it off |
| `tools/packet_flow.py OUTDIR` | Full medical packet: ZIP download, one-opening link, the hospital's page |
| `tools/ai_e2e.py`, `tools/hospital_e2e.py` | With the AI server on 8001: reading a document, Ask, hospital sign-in. Access code from `MEDORA_ACCESS_CODE` |

## Where things are

| Path | What it is |
|---|---|
| `src/screens/` | One file per area: `Home`, `Records`, `Docs` (a document), `Add`, `Visits`, `Ask`, `Brief` (Medical Share & Packet), `Account` (sign-in, settings), `LabDetail` |
| `src/store.tsx` | All the app's data and its types: the model the backend must store (see `deploy/db/001_schema.sql`) |
| `src/data.ts` | The made-up sample family |
| `src/i18n.tsx` | English and Arabic words, dates, numbers; settings (language, text size, theme) |
| `src/ui.tsx`, `src/chrome.tsx` | Shared parts: buttons, fields, rows, headers, the tab bar |
| `src/briefdoc.tsx` | The visit brief and packet cover sheet; encrypting and sharing a link |
| `src/doctor.tsx`, `doctor.html` | The read-only page a doctor opens from a link |
| `src/lib/` | Calls to the AI services (`api.ts`), the packet ZIP (`packet.ts`), page storage, preview links |
| `share-server.ts` | The prototype link server (memory only), for the dev and preview servers. The backend replaces it (document 12, section 5.9) |
| `public/` | Icons, the web app manifest, the service worker, sample pages |
| `FLOWS.md` | Every flow and screen, and the preview links |
| `DESIGN.md`, `DESIGN_DECISIONS.md` | The design system and why each choice was made |
| `ARABIC_REVIEW.md` | Arabic wording review |
| `LAUNCH.md`, `CHANGELOG.md` | What was checked before each round, and what changed |

The screenshot PDFs, design references and competitor research that the design notes mention are kept outside the
repository.

## Rules the app follows

- Nothing read by AI joins the record until the person checks it against the page.
- No result is called good or bad: the app shows the lab's own range and printed flag.
- No advice on medicines. AI answers point to their source document and page.
- Nothing goes to an AI model without the person's consent; the screen says why when something stops.
- Shared links are encrypted on the phone; the server never sees the key or the access code.
- Made-up data only, in code and in tests.
