"""Checks for stages 1-6: every screen and state, EN/AR x default/largest text.
Usage: stages.py OUTDIR [BASE] [only-prefix]
Checks per screen: sideways scroll, text off screen or cut, text under 13 px (x scale), targets under 48 px,
banned and technical words, console errors. Saves a full-page screenshot of each."""
import json
import os
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5173/'
ONLY = sys.argv[3] if len(sys.argv) > 3 else ''
HERE = pathlib.Path(__file__).resolve().parent
EMPTY = HERE / 'fixtures' / 'empty.pdf'; EXE = HERE / 'fixtures' / 'setup.exe'; PNG = HERE.parent / 'public' / 'icon-192.png'

S = [  # stage, name, query, action
    (1, 'home', 'r=home', None), (1, 'home-ahmed', 'r=home&person=ahmed', None), (1, 'person-sheet', 'r=home', 'person'), (1, 'add-sheet', 'r=home', 'add'),
    (1, 'labs', 'r=labs', None), (1, 'lab-hba1c', 'r=lab:hba1c', None), (1, 'meds', 'r=meds', None), (1, 'timeline', 'r=timeline', None),
    (2, 'add-scan', 'r=add:scan', None), (2, 'add-photo', 'r=add:photo', None), (2, 'add-file', 'r=add:file', 'cont'),
    (2, 'file-empty', 'r=add:file', 'f-empty'), (2, 'file-unsupported', 'r=add:file', 'f-exe'), (2, 'review', 'r=add:photo', 'f-png'),
    (2, 'add-link', 'r=add:link', None), (2, 'link-login', 'r=add:link', 'login'), (2, 'link-http', 'r=add:link', 'http'),
    (2, 'hospital', 'r=add:hospital', None), (2, 'hosp-choose', 'r=add:hospital&hosp=choose', None), (2, 'hosp-blocked', 'r=add:hospital&hosp=blocked', None),
    (2, 'hosp-synced', 'r=add:hospital&hosp=synced', None), (2, 'hosp-failed', 'r=add:hospital&hosp=failed', None), (2, 'hosp-expired', 'r=add:hospital&hosp=expired', None),
    (2, 'home-jobs', 'r=home&seed=jobs', None), (2, 'job-failed', 'r=job:j3&seed=jobs', None), (2, 'job-waiting', 'r=job:j2&seed=jobs', None), (2, 'job-reading', 'r=job:j1&seed=jobs', None),
    (2, 'check', 'r=check:sample-test&seed=check', None), (2, 'check-name', 'r=check:sample-test&seed=check-name', None),
    (2, 'check-fix', 'r=check:sample-test&seed=check', 'fix'), (2, 'check-done', 'r=check:sample-test&seed=check', 'allok'), (2, 'saved', 'r=check:sample-test&seed=check', 'save'),
    (3, 'visits', 'r=visits', None), (3, 'consent', 'r=consent', None), (3, 'typed', 'r=typed', None),
    (3, 'rec-ask', 'r=recording:v1', None), (3, 'rec-on', 'r=recording:v1&rec=rec', None), (3, 'rec-paused', 'r=recording:v1&rec=paused', None), (3, 'rec-call', 'r=recording:v1&rec=call', None),
    (3, 'rec-battery', 'r=recording:v1&rec=battery', None), (3, 'rec-storage', 'r=recording:v1&rec=storage', None), (3, 'rec-offline', 'r=recording:v1&rec=offline&offline=1', None),
    (3, 'rec-denied', 'r=recording:v1&rec=denied', None), (3, 'rec-finish', 'r=recording:v1&rec=rec', 'finish'),
    (3, 'visit-check', 'r=visit:v1', None), (3, 'visit-saved', 'r=visit:v1&seed=visit-saved', None), (3, 'visit-failed', 'r=visit:v2&seed=visit-failed', None),
    (4, 'doc-d01', 'r=doc:d01', None), (4, 'doc-d03', 'r=doc:d03', None), (4, 'doc-critical', 'r=doc:d13&seed=critical', None), (4, 'doc-delete', 'r=doc:d01', 'del'),
    (4, 'med', 'r=med:metformin', None), (4, 'med-stop', 'r=med:metformin', 'stop'), (4, 'med-edit', 'r=med-edit', None),
    (4, 'allergies', 'r=allergies', None), (4, 'appts', 'r=appts', None), (4, 'appt', 'r=appts:a1', None), (4, 'appt-edit', 'r=appt-edit', None), (4, 'summary', 'r=summary', None),
    (4, 'ask-first', 'r=ask', None), (4, 'ask-chats', 'r=ask&seed=chats', None), (4, 'ask-emergency', 'r=ask&seed=emergency', None), (4, 'ask-aioff', 'r=ask&ai=off', None),
    (4, 'ask-offline', 'r=ask&offline=1', None), (4, 'ask-typed', 'r=ask', 'ask'), (4, 'ask-word', 'r=ask&seed=chats', 'word'), (4, 'ask-history', 'r=ask-history&seed=chats', None),
    (5, 'brief-new', 'r=brief-new:a1', None), (5, 'brief-draft', 'r=brief:b1&seed=brief', None), (5, 'brief-ready', 'r=brief:b1&seed=brief-ready', None),
    (5, 'brief-link', 'r=brief:b1&seed=brief-ready', 'link'), (5, 'brief-wa', 'r=brief:b1&seed=brief-ready', 'wa'), (5, 'briefs', 'r=briefs&seed=brief', None),
    (5, 'packet-new', 'r=brief-new', 'packet'), (5, 'packet-draft', 'r=brief:p1&seed=packet', None), (5, 'packet-ready', 'r=brief:p1&seed=packet-ready', None), (5, 'packet-link', 'r=brief:p1&seed=packet-ready', 'plink'),
    (6, 'welcome', 'r=home&acct=welcome', None), (6, 'onboarding', 'r=home&acct=onboarding', None), (6, 'signin', 'r=home&acct=signin', None), (6, 'signin-expired', 'r=home&acct=signin&expired=1', None),
    (6, 'code', 'r=home&acct=code', None), (6, 'code-wrong', 'r=home&acct=code', 'wrongcode'), (6, 'code-expired', 'r=home&acct=code&otp=expired', None),
    (6, 'setup', 'r=home&acct=setup', None), (6, 'privacy-first', 'r=home&acct=privacy', None), (6, 'security-first', 'r=home&acct=security', None), (6, 'lock', 'r=home&acct=lock', None),
    (6, 'settings', 'r=settings', None), (6, 'privacy', 'r=privacy', 'hist'), (6, 'security', 'r=security', None), (6, 'export', 'r=export', None), (6, 'delete', 'r=delete', None),
    (6, 'testbuild', 'r=testbuild', None), (6, 'help', 'r=help', None), (6, 'help-q', 'r=help:judge', None), (6, 'family-add', 'r=family-add', None), (6, 'family-add-child', 'r=family-add', 'child'),
    (6, 'family', 'r=family:sarah', None), (6, 'notifications', 'r=notifications', None), (6, 'offline-home', 'r=home&offline=1', None),
]
CONFIGS = [tuple(c.split(':')) for c in os.environ['CONFIGS'].split(',')] if os.environ.get('CONFIGS') else [(l, s) for l in ('en', 'ar') for s in ('default', 'largest')]

BANNED = ['improved', 'normal', 'healthy', 'good', 'mild', 'slightly high',
          'consent key', 'ltr', 'rtl', 'bidi', 'passwordless', 'otp', 'approval gate', 'fhir', 'biomarker', 'biomarkers',
          'extracting clinical', 'cached', 'vault', 'store/ai/abroad', 'verified', 'scribe', 'ask ai', 'oauth', 'smart on',
          'طبيعي', 'تحسن', 'تحسّن', 'جيد', 'طفيف', 'مرتفع قليلا', 'مرتفع قليلاً', 'موثق', 'خزنة']

CHECK = (HERE / 'check.js').read_text()
# AXE=1 also runs axe-core (WCAG 2.2 A/AA rules) on each screen. color-contrast is left to the token table,
# because axe can't see text over the page image or under the sticky header correctly.
AXE = (HERE.parent / 'node_modules' / 'axe-core' / 'axe.min.js').read_text() if os.environ.get('AXE') else ''
AXE_RUN = """async () => { const r = await axe.run(document, { runOnly: { type: 'tag', values: ['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa','best-practice'] }, rules: { 'color-contrast': { enabled: false } } });
  return r.violations.map(v => ({ id: v.id, impact: v.impact, n: v.nodes.length, where: v.nodes.slice(0,2).map(n => n.target.join(' ')) })) }"""

def R(en, ar): return re.compile(f'^({en}|{ar})$')
def act(pg, a):
    btn = lambda en, ar: pg.get_by_role('button', name=R(en, ar)).first.click()
    if a == 'person': pg.locator('header button[aria-haspopup=dialog]').first.click()
    elif a == 'add': pg.locator('nav[aria-label=Medora] button').nth(2).click()
    elif a == 'cont': btn('Continue', 'متابعة')
    elif a == 'packet': pg.get_by_role('radio', name=R('Full medical packet', 'ملف طبي كامل')).click(); pg.wait_for_timeout(200)
    elif a == 'plink': pg.wait_for_timeout(500); btn('Make a link for the hospital or doctor', 'إنشاء رابط للمستشفى أو الطبيب'); pg.wait_for_timeout(1500)
    elif a in ('f-empty', 'f-exe', 'f-png'):
        btn('Continue', 'متابعة'); pg.wait_for_timeout(200)
        pg.locator('input[type=file]').set_input_files(str({'f-empty': EMPTY, 'f-exe': EXE, 'f-png': PNG}[a])); pg.wait_for_timeout(1200)
    elif a in ('login', 'http'):
        pg.locator('input').first.fill('https://mychart.example.org/login' if a == 'login' else 'http://lab.example.org/r.pdf'); btn('Get the document', 'جلب المستند')
    elif a in ('fix', 'allok', 'save'):
        if a == 'fix': btn('Fix', 'تصحيح')
        else:
            for _ in range(4): btn('Looks right', 'صحيح'); pg.wait_for_timeout(80)
            if a == 'save': pg.get_by_role('button', name=re.compile("^(Save to|حفظ في سجل)")).click()
    elif a == 'finish': btn('Finish visit', 'إنهاء الزيارة'); btn('Yes, finish', 'نعم، إنهاء'); pg.wait_for_timeout(800)
    elif a == 'del': btn('Delete this document', 'حذف هذا المستند')
    elif a == 'stop': btn('Mark as stopped', 'وضع علامة إيقاف')
    elif a == 'ask': pg.locator('#askq').fill('What was my last HbA1c?'); pg.get_by_role('button', name=R('Send', 'إرسال')).click()
    elif a == 'word': pg.locator('article button[aria-expanded]').first.click()
    elif a == 'link': btn('Make a link for the doctor', 'إنشاء رابط للطبيب'); pg.wait_for_timeout(1500)
    elif a == 'wa': btn('Make a link for the doctor', 'إنشاء رابط للطبيب'); pg.wait_for_timeout(1500); btn('Send the link', 'إرسال الرابط')
    elif a == 'wrongcode': pg.locator('input').first.fill('111111')
    elif a == 'hist': btn('See every choice you made', 'عرض كل اختياراتك')
    elif a == 'child': pg.locator('input[type=date]').fill('2016-04-02')
    pg.wait_for_timeout(500)

report = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for cfg in CONFIGS:
        lang, size = cfg[0], cfg[1]; theme = cfg[2] if len(cfg) > 2 else 'light'
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, reduced_motion='reduce')
        pg = ctx.new_page(); errs = []
        pg.on('console', lambda m, errs=errs: m.type == 'error' and errs.append(m.text[:200])); pg.on('pageerror', lambda e, errs=errs: errs.append(str(e)[:200]))
        for stage, name, q, a in S:
            if ONLY and not name.startswith(ONLY): continue
            key = f'{lang}-{size}' + ('-dark' if theme == 'dark' else '') + f'-s{stage}-{name}'
            try:
                pg.goto(f'{BASE}?{q}&lang={lang}&size={size}&theme={theme}'); pg.wait_for_load_state('networkidle'); pg.evaluate('localStorage.clear(); sessionStorage.clear()')
                pg.goto(f'{BASE}?{q}&lang={lang}&size={size}&theme={theme}'); pg.wait_for_load_state('networkidle'); pg.wait_for_timeout(250)
                if a: act(pg, a)
                res = pg.evaluate(CHECK)
                if AXE:
                    pg.add_script_tag(content=AXE); res['axe'] = pg.evaluate(AXE_RUN)
            except Exception as e:  # noqa: BLE001 - a screen that can't be reached is a problem to report, not a crash
                report[key] = {'error': str(e).splitlines()[0][:200]}; continue
            full = a not in ('person', 'add')
            if full: pg.add_style_tag(content='body{position:relative} header,.sticky{position:relative!important;top:auto!important} nav[aria-label=Medora]{position:absolute!important} form.fixed{position:absolute!important}')
            pg.screenshot(path=str(OUT / f'{key}.png'), full_page=full)
            low = res.pop('text').lower()
            res['banned'] = sorted({w for w in BANNED if re.search(r'(?<![a-z])' + re.escape(w) + r'(?![a-z])', low)})
            report[key] = {k: v for k, v in res.items() if v}
        report[f'{lang}-{size}-{theme}-console'] = errs
        ctx.close()
    b.close()
(OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
bad = {k: v for k, v in report.items() if v}
print(len(report), 'checked;', f'{len(bad)} with problems' if bad else 'no problems')
for k, v in bad.items(): print(k, json.dumps(v, ensure_ascii=False)[:300])
