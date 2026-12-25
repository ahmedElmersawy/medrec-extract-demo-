"""End-to-end: make a brief link in the app, open it as the doctor (wrong code, right code, both languages),
turn it off, open it again. Usage: doctor_flow.py OUTDIR [BASE]"""
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5173/'
ok = []
def check(name, cond): ok.append((name, bool(cond))); print(('PASS ' if cond else 'FAIL ') + name)

with sync_playwright() as p:
    b = p.chromium.launch()
    app = b.new_page(viewport={'width': 390, 'height': 844})
    app.context.grant_permissions(['clipboard-read', 'clipboard-write'])
    # A brief in both languages, ready.
    app.goto(BASE + '?r=brief:b1&seed=brief-ready'); app.wait_for_load_state('networkidle')
    app.evaluate("localStorage.clear()"); app.goto(BASE + '?r=brief:b1&seed=brief-ready'); app.wait_for_load_state('networkidle')
    app.get_by_role('button', name='Make a link for the doctor').click(); app.wait_for_timeout(1500)
    code = re.search(r'Access code: (\d{6})', app.locator('body').inner_text().replace('\n', ' '))
    check('link made with a 6-digit code', code)
    app.get_by_role('button', name='Copy').click(); url = app.evaluate('navigator.clipboard.readText()')
    check('link points at the doctor page', '/doctor.html#' in url)
    doc = b.new_page(viewport={'width': 800, 'height': 1000})
    doc.goto(url); doc.wait_for_load_state('networkidle')
    check('key removed from the address bar', '#' not in doc.url)
    doc.locator('#code').fill('000000' if code.group(1) != '000000' else '111111'); doc.get_by_role('button', name=re.compile('^(Open|فتح)$')).click(); doc.wait_for_timeout(800)
    check('wrong code refused', 'not right' in doc.locator('body').inner_text()); doc.screenshot(path=str(OUT / 'doctor-wrong.png'))
    doc.locator('#code').fill(code.group(1)); doc.get_by_role('button', name=re.compile('^(Open|فتح)$')).click(); doc.wait_for_timeout(800)
    t = doc.locator('body').inner_text()
    check('brief opens with the right code', 'Visit summary' in t and 'Nadia Al-Mansoor' in t)
    check('footer says not checked by a clinician', 'Not checked by a clinician' in t)
    check('no draft mark on the shared brief', 'DRAFT' not in t)
    doc.screenshot(path=str(OUT / 'doctor-open.png'), full_page=True)
    # The patient sees the open, then turns the link off.
    app.get_by_role('button', name='Check again').click(); app.wait_for_timeout(1000)
    check('patient sees the open', re.search(r'(iPhone|Android|Mac|Windows|browser)', app.locator('body').inner_text()))
    app.get_by_role('button', name='Turn off this link').click(); app.wait_for_timeout(800)
    check('link shows turned off', 'Turned off' in app.locator('body').inner_text())
    doc2 = b.new_page(); doc2.goto(url); doc2.wait_for_load_state('networkidle')
    doc2.locator('#code').fill(code.group(1)); doc2.get_by_role('button', name=re.compile('^(Open|فتح)$')).click(); doc2.wait_for_timeout(800)
    check('turned-off link refused', 'turned this link off' in doc2.locator('body').inner_text()); doc2.screenshot(path=str(OUT / 'doctor-off.png'))
    doc3 = b.new_page(); doc3.goto(BASE + 'doctor.html'); doc3.wait_for_load_state('networkidle')
    check('incomplete link explained', 'not complete' in doc3.locator('body').inner_text())
    # A both-language brief, opened in an Arabic browser.
    app.goto(BASE + '?r=brief:b1&seed=brief-both'); app.wait_for_load_state('networkidle')
    app.get_by_role('button', name='Make a link for the doctor').click(); app.wait_for_timeout(1500)
    code2 = re.search(r'Access code: (\d{6})', app.locator('body').inner_text().replace('\n', ' ')).group(1)
    app.get_by_role('button', name='Copy').click(); url2 = app.evaluate('navigator.clipboard.readText()')
    ctx = b.new_context(locale='ar-SA', viewport={'width': 800, 'height': 1000}); d4 = ctx.new_page()
    d4.goto(url2); d4.wait_for_load_state('networkidle')
    check('doctor page in Arabic for an Arabic browser', 'رمز الدخول' in d4.locator('body').inner_text() and d4.evaluate('document.dir') == 'rtl')
    d4.locator('#code').fill(code2); d4.locator('button[type=submit]').click(); d4.wait_for_timeout(800)
    t4 = d4.locator('body').inner_text()
    check('both languages shown', 'Visit summary' in t4 and 'ملخص الزيارة' in t4)
    check('Arabic footer', 'لم يراجعه أي طبيب' in t4)
    d4.screenshot(path=str(OUT / 'doctor-both-ar.png'), full_page=True)
    b.close()
print(sum(c for _, c in ok), 'of', len(ok), 'passed')
