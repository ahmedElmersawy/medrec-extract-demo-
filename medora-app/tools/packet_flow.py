"""End-to-end: Medical Share & Packet, the full packet. Set it up from the Records shortcut, check the draft,
download the ZIP, make a one-opening link, open it as the hospital, and see that it can't be opened twice.
Usage: python3 tools/packet_flow.py OUTDIR  (dev server on 127.0.0.1:5173)"""
import pathlib
import re
import sys
import zipfile

from playwright.sync_api import sync_playwright

BASE = 'http://127.0.0.1:5173/'
OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
ok = []
def check(name, cond):
    ok.append((name, bool(cond))); print('PASS' if cond else 'FAIL', name)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={'width': 390, 'height': 844}, permissions=['clipboard-read', 'clipboard-write'], accept_downloads=True)
    app = ctx.new_page(); errs = []
    app.on('pageerror', lambda e: errs.append(str(e)[:200]))
    app.goto(BASE + '?r=timeline&seed=sample&frame=0'); app.wait_for_load_state('networkidle')
    app.evaluate('localStorage.clear()'); app.goto(BASE + '?r=timeline&seed=sample&frame=0'); app.wait_for_load_state('networkidle')
    # @11 from the Records header shortcut
    app.get_by_role('button', name='Medical Share & Packet').click(); app.wait_for_timeout(300)
    t = app.locator('body').inner_text()
    check('Records shortcut opens the set-up screen', 'Quick visit brief' in t and 'Full medical packet' in t)
    app.get_by_role('radio', name='Full medical packet').click(); app.wait_for_timeout(200)
    t = app.locator('body').inner_text()
    check('packet shows date range, attachments and link expiry', 'All dates' in t and 'Original documents to attach' in t and 'One opening only' in t)
    app.get_by_label('Blood type', exact=True).fill('O+')
    app.get_by_label('Emergency contact name').fill('Ahmed Al-Mansoor')
    app.get_by_label('Emergency contact phone').fill('+966 50 000 0000')
    app.screenshot(path=str(OUT / 'p11-setup.png'), full_page=True)
    app.get_by_role('button', name='Make the packet draft').click(); app.wait_for_timeout(1200)
    # @12 preview
    t = app.locator('body').inner_text()
    check('draft shows the cover sheet', 'Medical packet: cover sheet' in t and 'DRAFT' in t)
    check('cover has blood type and emergency contact', 'O+' in t and 'Ahmed Al-Mansoor' in t)
    check('checklist with total pages and size', re.search(r'Cover sheet \+ \d+ documents? · \d+ pages? · [\d.]+ (KB|MB)', t))
    check('documents without an original say so', 'listed on the cover only' in t)
    app.screenshot(path=str(OUT / 'p12-preview.png'), full_page=True)
    app.get_by_role('checkbox', name=re.compile('I checked this packet')).click() if app.get_by_role('checkbox', name=re.compile('I checked this packet')).count() else app.get_by_text('I checked this packet').click()
    app.wait_for_timeout(300)
    # @13 share and download
    with app.expect_download() as dl:
        app.get_by_role('button', name='Download the packet (ZIP)').click()
    z = zipfile.ZipFile(dl.value.path())
    names = z.namelist()
    check('ZIP has the cover and the original', '00 Cover sheet.html' in names and any(n.endswith('.svg') for n in names))
    check('ZIP cover is the checked version', b'DRAFT' not in z.read('00 Cover sheet.html') and b'Medical packet: cover sheet' in z.read('00 Cover sheet.html'))
    app.get_by_role('radio', name=re.compile('One opening only')).click()
    app.get_by_role('button', name='Make a link for the hospital or doctor').click(); app.wait_for_timeout(2000)
    t = app.locator('body').inner_text().replace('\n', ' ')
    code = re.search(r'Access code: (\d{6})', t)
    check('link made with QR, badge and revoke reminder', code and app.locator('img[alt^="QR code"]').count() and 'One opening only' in t and 'turn this link off at any time' in t)
    app.get_by_role('button', name='Copy the link').click(); url = app.evaluate('navigator.clipboard.readText()')
    app.screenshot(path=str(OUT / 'p13-share.png'), full_page=True)
    # @14 the hospital's page
    dctx = b.new_context(viewport={'width': 1000, 'height': 1000}, accept_downloads=True); doc = dctx.new_page()
    doc.goto(url); doc.wait_for_load_state('networkidle')
    doc.locator('#code').fill(code.group(1)); doc.locator('button[type=submit]').click(); doc.wait_for_timeout(1200)
    t = doc.locator('body').inner_text()
    check('hospital sees the cover then the documents', 'Medical packet: cover sheet' in t and 'Original documents' in t and t.index('cover sheet') < t.index('Original documents'))
    check('one-opening notice shown', 'one opening' in t)
    doc.locator('details summary', has_text='Metabolic panel').click(); doc.wait_for_timeout(300)
    check('a document opens in place', doc.locator('details[open] img').count() == 1)
    with doc.expect_download() as dl2:
        doc.get_by_role('button', name='Download all (ZIP)').click()
    check('hospital can download all', zipfile.ZipFile(dl2.value.path()).namelist())
    doc.screenshot(path=str(OUT / 'p14-hospital.png'), full_page=True)
    d2 = dctx.new_page(); d2.goto(url); d2.wait_for_load_state('networkidle')
    d2.locator('#code').fill(code.group(1)); d2.locator('button[type=submit]').click(); d2.wait_for_timeout(800)
    check('second opening refused', 'opened already' in d2.locator('body').inner_text())
    app.get_by_role('button', name='Check again').first.click(); app.wait_for_timeout(800)
    t = app.locator('body').inner_text()
    check('patient sees it was opened once and no longer works', 'Opened 1 time' in t and 'no longer works' in t)
    # a 24-hour link, turned off
    app.get_by_role('radio', name='24 hours').click()
    app.get_by_role('button', name='Make a link for the hospital or doctor').click(); app.wait_for_timeout(2000)
    app.get_by_role('button', name='Copy the link').first.click(); url3 = app.evaluate('navigator.clipboard.readText()')
    check('24-hour badge', 'Works until' in app.locator('body').inner_text())
    app.get_by_role('button', name='Turn off this link').first.click(); app.wait_for_timeout(600)
    d3 = dctx.new_page(); d3.goto(url3); d3.wait_for_load_state('networkidle')
    d3.locator('#code').fill('123456'); d3.locator('button[type=submit]').click(); d3.wait_for_timeout(800)
    check('turned-off packet refused', 'turned this link off' in d3.locator('body').inner_text())
    check('no page errors', not errs)
    b.close()
print(sum(c for _, c in ok), 'of', len(ok), 'passed')
