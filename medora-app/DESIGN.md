# Medora design rules

> 20 Dec 2026: the refinement pass changed tabs to Home · Records · Ask, the type scale to 28/22/17/15/13 and more. DESIGN_DECISIONS.md is the current source; where the two disagree, it wins. Per-screen changes are in CHANGELOG.md.


The evidence is in `medrec-extract-demo/reports/Medora visual design direction.md`. The tokens are in `src/index.css`.

## Structure
- Similar items go in a grouped list: a white group (14px radius) on warm paper, rows at least 60px tall, and a hairline between rows. Don't put each item on its own card. Don't put shadows on rows.
- A screen has at most one card, and it holds the thing that matters now (home: the next visit or a document being read). Only that card gets `shadow-1`.
- No icons in tinted squares. If a row needs an icon, it is a plain 22px Lucide icon in ink-2. Most rows need none.
- No floating action button. Actions are labelled: an accent text row ("Add a document") or a header text button ("Add").
- AI answers are text on the page, not bubbles. Only the patient's own message sits in a bubble (accent tint).

## Colour
- One accent, plum `#6B3A6E`. It marks primary buttons, links, the selected tab and focus, and nothing else.
- Neutrals are warm: paper `#F6F3EE`, ink `#1C1A17`, ink-2 `#57524B`, ink-3 `#6E685F` (the lowest text tone allowed).
- Status is never shown by colour alone: High is ▲ plus a word on amber, Low is ▼ plus a word on blue. Critical is a solid red block. Normal stays plain ink with a check, never green.

## Type
- IBM Plex Sans, with IBM Plex Sans Arabic for Arabic.
- Body 17px. Secondary text 15px. Nothing a patient must read is under 14px.
- Weights are 400, 500 and 600. No all-caps.
- Numbers use `tnum`. A number and its unit are joined by a non-breaking space (`nb()`).
- Arabic gets line height 1.7 and no letter-spacing.

## Shape
- Radius 6 for chips, 10 for buttons and inputs, 14 for groups, 20 for the top of sheets. Full circles are for avatars only.
- Primary buttons are 52px tall, and there is one per screen.

## Motion
- Opening a deeper screen: 280ms slide from the reading side (mirrored in Arabic).
- Tab and person changes: 180ms fade.
- Sheets: 300ms.
- Pressed buttons scale to 0.97 over 100ms.
- No motion on chat messages, charts, lists or toggles.
- With reduced motion, every animation becomes a 150ms fade.
