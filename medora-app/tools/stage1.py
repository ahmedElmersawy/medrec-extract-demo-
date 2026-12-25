"""Stage 1 checks: every screen and state, EN/AR x default/largest text. Usage: stage1.py OUTDIR [BASE]"""
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

OUT = pathlib.Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True)
BASE = sys.argv[2] if len(sys.argv) > 2 else 'http://127.0.0.1:5173/'

SHOTS = [  # name, query, action
    ('home', 'r=home', None),
    ('home-ahmed', 'r=home&person=ahmed', None),
    ('person-sheet', 'r=home', 'person'),
    ('add-sheet', 'r=home', 'add'),
    ('labs', 'r=labs', None),
    ('lab-glucose', 'r=lab-glucose', None),
    ('lab-hba1c', 'r=lab-hba1c', None),
    ('lab-hba1c-added', 'r=lab-hba1c', 'addq'),
    ('meds', 'r=meds', None),
    ('timeline', 'r=timeline', None),
    ('timeline-nomatch', 'r=timeline', 'nomatch'),
    ('later', 'r=home', 'later'),
    ('visits', 'r=visits', None),
]
CONFIGS = [(l, s) for l in ('en', 'ar') for s in ('default', 'largest')]

BANNED = ['improved', 'normal', 'healthy', 'good', 'mild', 'slightly high',
          'consent key', 'ltr', 'rtl', 'bidi', 'passwordless', 'otp', 'approval gate', 'fhir', 'biomarker',
          'extracting clinical', 'cached', 'vault', 'care hub', 'medical records ai', 'v2.4', 'verified', 'scribe', 'ask ai',
          'طبيعي', 'تحسن', 'تحسّن', 'جيد', 'طفيف', 'مرتفع قليلا', 'مرتفع قليلاً', 'موثق', 'خزنة']

CHECK = r"""() => {
  const W = innerWidth, out = {sideways: document.documentElement.scrollWidth > W + 1, off: [], cut: [], small: [], targets: []};
  const vis = el => { const r = el.getBoundingClientRect(); const cs = getComputedStyle(el); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  for (const el of document.querySelectorAll('body *')) {
    if (!vis(el) || el.closest('.sr-only')) continue;
    const r = el.getBoundingClientRect(), cs = getComputedStyle(el);
    const own = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim());
    if (!el.closest('[data-scroll-x]') && (r.right > W + 1 || r.left < -1) && own) out.off.push(el.textContent.trim().slice(0, 40));
    if (own && parseFloat(cs.fontSize) < 13 * (parseFloat(getComputedStyle(document.documentElement).fontSize) / 16) - 0.01) out.small.push(el.textContent.trim().slice(0, 30) + ' ' + cs.fontSize);
    if (own && (cs.overflow === 'hidden' || cs.textOverflow === 'ellipsis') && (el.scrollWidth > el.clientWidth + 1)) out.cut.push(el.textContent.trim().slice(0, 40));
  }
  for (const el of document.querySelectorAll('button, a, input, [role=tab]')) {
    if (!vis(el)) continue; const r = el.getBoundingClientRect();
    if (r.height < 47.5 || r.width < 47.5) out.targets.push((el.getAttribute('aria-label') || el.textContent.trim()).slice(0, 30) + ` ${Math.round(r.width)}x${Math.round(r.height)}`);
  }
  out.text = document.body.innerText;
  return out;
}"""

def act(pg, a):
    if a == 'person': pg.get_by_role('button', name=re.compile('Change person|تغيير الشخص')).click()
    elif a == 'add': pg.locator('nav[aria-label=Medora] button').nth(2).click()
    elif a == 'addq': pg.get_by_role('button', name=re.compile('Add to my questions|إضافة إلى أسئلتي')).click()
    elif a == 'nomatch': pg.get_by_role('searchbox').fill('zzz')
    elif a == 'later': pg.get_by_role('button', name=re.compile('^(Record a visit|تسجيل زيارة)$')).click()
    pg.wait_for_timeout(450)

report = {}
with sync_playwright() as p:
    b = p.chromium.launch()
    for lang, size in CONFIGS:
        ctx = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, reduced_motion='reduce')
        pg = ctx.new_page(); errs = []
        pg.on('console', lambda m, errs=errs: m.type == 'error' and errs.append(m.text)); pg.on('pageerror', lambda e, errs=errs: errs.append(str(e)))
        for name, q, a in SHOTS:
            pg.goto(f'{BASE}?{q}&lang={lang}&size={size}'); pg.wait_for_load_state('networkidle'); pg.evaluate('localStorage.clear()')
            pg.goto(f'{BASE}?{q}&lang={lang}&size={size}'); pg.wait_for_load_state('networkidle'); pg.wait_for_timeout(250)
            if a: act(pg, a)
            key = f'{lang}-{size}-{name}'
            res = pg.evaluate(CHECK)
            full = a not in ('person', 'add')
            if full: pg.add_style_tag(content='body{position:relative} nav[aria-label=Medora]{position:absolute!important}')
            pg.screenshot(path=str(OUT / f'{key}.png'), full_page=full)
            low = res.pop('text').lower()
            res['banned'] = sorted({w for w in BANNED if re.search(r'(?<![a-z])' + re.escape(w) + r'(?![a-z])', low)})
            report[key] = {k: v for k, v in res.items() if v}
        report[f'{lang}-{size}-console'] = errs
        ctx.close()
    b.close()
(OUT / 'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=1))
bad = {k: v for k, v in report.items() if v and not (isinstance(v, dict) and not v)}
print(len(report), 'checked;', 'problems:' if bad else 'no problems')
for k, v in bad.items(): print(k, json.dumps(v, ensure_ascii=False)[:400])
