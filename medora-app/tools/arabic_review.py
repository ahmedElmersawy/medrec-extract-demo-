"""Builds ARABIC_REVIEW.md: every Arabic line in the app, with its English, for a native reviewer.
Sources: the `ar` strings in src/i18n.tsx, every tr('English', 'عربي') call, and every { en, ar } pair in code and data."""
import datetime
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
AR = re.compile(r'[؀-ۿ]')
STR = r"(?:'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`|\"(?:[^\"\\]|\\.)*\")"
TR = re.compile(r"tr\(\s*(" + STR + r")\s*,\s*(" + STR + r")\s*\)")
PAIR = re.compile(r"en:\s*(" + STR + r")\s*,\s*ar:\s*(" + STR + r")")
LIST = re.compile(r"\[\s*(" + STR + r")\s*,\s*(" + STR + r")\s*(?:,\s*(" + STR + r")\s*,\s*(" + STR + r"))?\s*\]")
un = lambda s: s[1:-1].replace("\\'", "'").replace('|', '\\|')

def i18n_rows():
    t = (SRC / 'i18n.tsx').read_text()
    en_block = t[t.index('const en'):t.index('const ar')]
    ar_block = t[t.index('const ar'):t.index('export function useT')]
    key = re.compile(r"(\w+):\s*(?:\([^)]*\)\s*=>\s*)?(" + STR + ")")
    en = {k: un(v) for k, v in key.findall(en_block)}
    return [(k, en.get(k, ''), un(v)) for k, v in key.findall(ar_block) if AR.search(v)]

out = [f'# Arabic lines for native review (stages 1–6, {datetime.date.today():%d %b %Y})', '',
       'Every Arabic line in the build, next to its English. `${…}` marks names, numbers and dates the app fills in.',
       'Please check wording, gender (the app avoids gendered forms where it can), numbers and dates, and anything that reads as machine-translated.', '']
out += ['## Interface words (`src/i18n.tsx`)', '', '| Key | English | Arabic |', '|---|---|---|']
out += [f'| {k} | {e.replace("|", "/")[:120]} | {a.replace("|", "/")[:160]} |' for k, e, a in i18n_rows()]
total = 0
for f in sorted(SRC.rglob('*.ts*')):
    if f.name == 'i18n.tsx': continue
    t = f.read_text(); rows = []
    for m in TR.finditer(t): rows.append((un(m.group(1)), un(m.group(2))))
    for m in PAIR.finditer(t): rows.append((un(m.group(1)), un(m.group(2))))
    for m in LIST.finditer(t):
        g = m.groups()
        if g[2] and AR.search(g[2]) and not AR.search(g[0]): rows.append((un(g[0]), un(g[2])))
        if g[3] and AR.search(g[3]) and not AR.search(g[1]): rows.append((un(g[1]), un(g[3])))
        if not g[2] and AR.search(g[1]) and not AR.search(g[0]): rows.append((un(g[0]), un(g[1])))
    seen, uniq = set(), []
    for e, a in rows:
        if AR.search(a) and (e, a) not in seen: seen.add((e, a)); uniq.append((e, a))
    if not uniq: continue
    total += len(uniq)
    out += ['', f'## `{f.relative_to(ROOT)}` ({len(uniq)})', '', '| English | Arabic |', '|---|---|']
    out += [f'| {e} | {a} |' for e, a in uniq]
out.insert(4, f'{len(i18n_rows())} interface words and {total} other lines.\n')
(ROOT / 'ARABIC_REVIEW.md').write_text('\n'.join(out) + '\n')
print(len(i18n_rows()), 'interface words,', total, 'other lines')
