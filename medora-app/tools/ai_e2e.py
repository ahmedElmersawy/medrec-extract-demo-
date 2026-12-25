"""End-to-end check of the real AI features through the app (made-up documents and audio only).
Reads the access code from $MEDORA_ACCESS_CODE or ~/medrec-demo-access-code.txt and never prints it.
Usage: ai_e2e.py OUTDIR [BASE]"""
import os
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5173/'
CODE = (os.environ.get('MEDORA_ACCESS_CODE') or pathlib.Path('~/medrec-demo-access-code.txt').expanduser().read_text()).strip()
HERE = pathlib.Path(__file__).resolve().parent
PDF = HERE.parent / 'public' / 'samples' / 'sa2_lab_2026-03-15.pdf'
WAV = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else None
results = []

def ok(name, cond, extra=''):
    results.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name + (f' ({extra})' if extra else ''), flush=True)

def wait_text(pg, pattern, secs):
    end = time.time() + secs
    while time.time() < end:
        t = pg.inner_text('body')
        m = re.search(pattern, t)
        if m: return m.group(0)
        pg.wait_for_timeout(1000)
    return None

def enter_code(pg):
    pg.fill('#codebox', CODE); pg.get_by_role('button', name='Save and continue').click()

args = ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']
if WAV: args.append(f'--use-file-for-fake-audio-capture={WAV}')
with sync_playwright() as p:
    b = p.chromium.launch(args=args)
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, permissions=['microphone', 'camera'])
    pg = ctx.new_page()
    errs = []; pg.on('console', lambda m: m.type == 'error' and errs.append(m.text[:200]))

    # 1. Reading a document: no code yet → the code box appears on the failed job; enter it → it reads.
    pg.goto(BASE + '?r=add:file&lang=en'); pg.wait_for_load_state('networkidle')
    pg.set_input_files('input[type=file]', str(PDF))
    pg.get_by_role('button', name='Read this document').click()
    pg.wait_for_timeout(1500)
    pg.get_by_role('button', name=re.compile('Lab result')).first.click()
    ok('document without code shows the code box', pg.locator('#codebox').count() == 1)
    enter_code(pg)
    pg.wait_for_timeout(2500)
    if pg.get_by_role('button', name='Allow and read').count():
        ok('asks permission to process outside the region', True)
        pg.get_by_role('button', name='Allow and read').click()
    t0 = time.time()
    got = wait_text(pg, r'Check what was read|Ready to check|couldn.t read it this time|Nothing readable|No health details', 240)
    ok('document read by AI after entering the code', got == 'Check what was read', f'{got}, {time.time() - t0:.0f}s')
    if got == 'Check what was read':
        n = pg.get_by_role('button', name='Looks right').count()
        ok('values wait for the person to check them', n > 0, f'{n} values')
        pg.screenshot(path=str(OUT / '1-check.png'), full_page=True)

    # 2. Ask: a question code cannot answer goes to the AI and comes back with a source or "not in the record".
    pg.goto(BASE + '?r=ask&lang=en'); pg.wait_for_load_state('networkidle')
    pg.fill('#askq', 'Which clinics or labs did my documents come from?'); pg.locator('form[aria-label="Ask a question"] button[type=submit]').click()
    t0 = time.time()
    got = wait_text(pg, r'Source:|isn.t in Nadia.s documents|couldn.t confirm|couldn.t answer|needs the test access code', 120)
    ok('Ask answered by the AI', got and ('Source' in got or 'documents' in got), f'{got}, {time.time() - t0:.0f}s')
    pg.screenshot(path=str(OUT / '2-ask.png'), full_page=True)

    # 3. Visit note: record made-up audio through the fake microphone, finish, get a note.
    if WAV:
        pg.goto(BASE + '?r=consent&lang=en'); pg.wait_for_load_state('networkidle')
        pg.get_by_role('button', name='Everyone agreed. Start recording').click()
        pg.wait_for_timeout(800)
        if pg.get_by_role('button', name='Continue').count(): pg.get_by_role('button', name='Continue').first.click()
        ok('recording started', wait_text(pg, r'Recording', 15) is not None)
        pg.wait_for_timeout(34000)
        pg.get_by_role('button', name='Finish visit').click(); pg.get_by_role('button', name='Yes, finish').click()
        t0 = time.time()
        got = wait_text(pg, r'Check each part against what you remember|The note couldn.t be made', 300)
        ok('visit note made by AI', got and got.startswith('Check each part'), f'{got}, {time.time() - t0:.0f}s')
        pg.screenshot(path=str(OUT / '3-visit.png'), full_page=True)

    # The one expected refusal: reading asked before processing outside the region was allowed (403, then "Allow and read").
    errs = [e for e in errs if 'status of 403' not in e]
    ok('no console errors', not errs, '; '.join(errs[:3]))
    b.close()
print(f"{sum(r for _, r in results)} of {len(results)} passed")
