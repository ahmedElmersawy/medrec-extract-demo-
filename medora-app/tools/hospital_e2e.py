"""End-to-end check of "Connect a hospital" with the public SMART sandbox (made-up patients).
Usage: hospital_e2e.py [patient index, default 1]. Reads the access code from $MEDORA_ACCESS_CODE or ~/medrec-demo-access-code.txt, never prints it."""
import json
import os
import pathlib
import re
import sys
import time

from playwright.sync_api import sync_playwright

code = (os.environ.get('MEDORA_ACCESS_CODE') or pathlib.Path('~/medrec-demo-access-code.txt').expanduser().read_text()).strip()
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':390,'height':844}); pg=ctx.new_page()
    pg.goto('http://127.0.0.1:5173/?r=add:hospital&lang=en'); pg.evaluate(f"localStorage.setItem('medora.code', {json.dumps(code)})")
    pg.goto('http://127.0.0.1:5173/?r=add:hospital&lang=en'); pg.wait_for_load_state('networkidle')
    pg.get_by_role('button', name=re.compile('SMART test hospital')).click()
    with ctx.expect_page() as pop:
        pg.get_by_role('button', name=re.compile('Sign in on SMART')).click()
    def h(r):
        if '/demo/connect/result' in r.url and r.status==200:
            d=r.json()
            if d.get('status')!='waiting': print('RESULT', d.get('status'), d.get('error'), d.get('provider'), 'docs', len(d.get('documents') or []), 'not_read', d.get('not_read'), 'skipped', d.get('skipped'), [(x['label'][:50], x['extraction'].get('document_type'), len(x['extraction'].get('labs') or []), len(x['extraction'].get('medications') or []), len(x['extraction'].get('vitals') or []), len(x['extraction'].get('allergies') or []), len(x['extraction'].get('conditions') or [])) for x in (d.get('documents') or [])][:12])
    pg.on('response', h)
    w=pop.value; w.wait_for_load_state('networkidle'); pg.wait_for_timeout(1500)
    w.locator('select').first.select_option(index=int(sys.argv[1]) if len(sys.argv)>1 else 1)
    w.get_by_role('button', name=re.compile('Login', re.IGNORECASE)).click()
    w.wait_for_url(re.compile('authorize-app'), timeout=30000)
    w.get_by_role('button', name=re.compile('Approve|Allow|Authorize', re.IGNORECASE)).first.click()
    t0=time.time(); txt=''
    while time.time()-t0 < 150:
        pg.wait_for_timeout(2000); txt=pg.inner_text('main')
        if re.search(r'Connected to|didn.t finish', txt): break
    print(f'{time.time()-t0:.0f}s APP:', txt.replace('\n',' / ')[:300])
    pg.screenshot(path='/tmp/hospital_done.png', full_page=True)
    if 'Connected to' in txt:
        pg.get_by_role('button', name='Go to Home').click(); pg.wait_for_timeout(1000)
        print('HOME:', pg.inner_text('main').replace('\n',' / ')[:600]); pg.screenshot(path='/tmp/hospital_home.png', full_page=True)
        rows = pg.get_by_role('button', name=re.compile('SMART test hospital'))
        if rows.count():
            rows.first.click(); pg.wait_for_timeout(1500)
            print('CHECK:', pg.inner_text('main').replace('\n',' / ')[:300])
            pg.get_by_role('button', name='All look right').click(); pg.wait_for_timeout(500)
            save = pg.get_by_role('button', name=re.compile('^Save'))
            print('save enabled:', save.first.is_enabled(), save.first.inner_text()); save.first.click(); pg.wait_for_timeout(1200)
            print('AFTER SAVE:', pg.inner_text('main').replace('\n',' / ')[:200]); pg.screenshot(path='/tmp/hospital_check.png')
    b.close()
