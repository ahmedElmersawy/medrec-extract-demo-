import { CalendarDays, ExternalLink, FileText, ListChecks, Plus, Search, ShieldAlert, Sparkles, X } from 'lucide-react'
import { useState } from 'react'
import { TrendChart } from '../charts'
import { Header, Page } from '../chrome'
import { LAB, supplyEnds, type DocKind, type Result } from '../data'
import { useT } from '../i18n'
import { useNav, type Seg } from '../nav'
import { useStore } from '../store'
import { Button, Card, cx, Fwd, RangeText, Row, RowGroup, SectionHead, StatusTag, usePerson, Val } from '../ui'
import { EmptyRecord, KIND_ICON, SampleStrip } from './Home'

export function Records({ seg }: { seg: Seg }) {
  const { t } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, self, short } = usePerson()
  const segs: [Seg, string][] = [['timeline', t.segTimeline], ['meds', t.segMeds], ['labs', t.segLabs]]
  const empty = !st.docs.some((d) => d.person === p.id) && !st.meds.some((m) => m.person === p.id)
  return (
    <>
      <Header share />
      <Page className="pt-4">
        <h1 className="sr-only">{t.tabRecords}</h1>
        <SampleStrip />
        <div role="tablist" aria-label={t.tabRecords} className="flex gap-1 rounded-full border border-line bg-card p-1">
          {segs.map(([id, label]) => (
            <button key={id} role="tab" type="button" aria-selected={seg === id} onClick={() => nav.go({ name: 'records', seg: id })}
              className={cx('min-h-12 flex-1 rounded-full px-2 py-2 text-body leading-tight', seg === id ? 'bg-accent font-semibold text-white' : 'font-medium text-ink-2 active:bg-tint')}>
              {label}
            </button>
          ))}
        </div>
        <div role="tabpanel" className="mt-5">
          {empty && seg !== 'meds' ? <EmptyRecord self={self} short={short} /> : seg === 'labs' ? <Labs /> : seg === 'meds' ? <Meds /> : <Timeline />}
        </div>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- lab results
function Summary() {
  const { lang, fmt, l } = useT()
  const st = useStore()
  const all = st.results('nadia')
  const [g, a, ldl, e] = ['glucose', 'hba1c', 'ldl', 'egfr'].map((id) => all.find((r) => r.id === id)!)
  const v = (r: Result) => <b className="font-semibold"><Val v={r.value} unit={r.unit} digits={r.dp} /></b>
  const date = fmt.dayMonth(g.history.at(-1)!.date)
  if (lang === 'ar') return (
    <p className="mt-2 text-body">
      في {date}، قاس {l(LAB)} سكر الدم الصائم: {v(g)}، وهي قيمة أعلى من نطاق المختبر <RangeText r={g.range} unit={g.unit} />.
      {' '}أما <bdi dir="ltr">HbA1c</bdi> ({v(a)}) و<bdi dir="ltr">LDL</bdi> ({v(ldl)}) و<bdi dir="ltr">eGFR</bdi> ({v(e)}) فضمن نطاقات المختبر.
    </p>
  )
  return (
    <p className="mt-2 text-body">
      On {date}, {l(LAB)} measured fasting glucose at {v(g)}. That is above the lab's range of <RangeText r={g.range} unit={g.unit} />.
      {' '}HbA1c ({v(a)}), LDL cholesterol ({v(ldl)}) and eGFR ({v(e)}) are within the lab's ranges.
    </p>
  )
}

export function ChangeLine({ r, since = 'first' }: { r: Result; since?: 'first' | 'prev' }) {
  const { t, fmt } = useT()
  const h = r.history
  if (h.length < 2) return null
  const first = since === 'first' ? h[0] : h[h.length - 2], last = h.at(-1)!
  const diff = Math.round((last.value - first.value) * 100) / 100
  const when = since === 'first' ? t.inMonth(fmt.monthLong(first.date)) : t.onDate(fmt.dayMonth(first.date))
  const prev = <Val v={first.value} unit={r.unit} digits={r.dp} />
  const d = fmt.num(Math.abs(diff), r.dp)
  const txt = diff < 0 ? t.lower(d, when, '\u0000') : diff > 0 ? t.higher(d, when, '\u0000') : t.same(when)
  const [a, b] = txt.split('\u0000')
  return <p className="text-body text-ink-2">{a}{b !== undefined && <>{prev}{b}</>}</p>
}

function Labs() {
  const { t, fmt, l, lx, lang, tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const results = st.results(p.id)
  const sample = results.some((r) => r.id === 'hba1c')
  const a1c = results.find((r) => r.id === 'hba1c')
  if (!results.length) return <Card className="px-4 py-6 text-center"><p className="text-body">{tr('No lab results in the record yet.', 'لا توجد نتائج تحاليل في السجل بعد.')}</p><Button className="mt-4" onClick={() => nav.openSheet('add')}>{t.addDoc}</Button></Card>
  const byDate = new Map<string, Result[]>()
  for (const r of results) { const d = r.history.at(-1)!.date; byDate.set(d, [...(byDate.get(d) ?? []), r]) }
  return (
    <>
      {sample && (
        <section aria-labelledby="sum" className="mb-4 rounded-card border border-line bg-tint px-4 py-4">
          <p className="flex items-center gap-2 text-meta font-semibold"><Sparkles aria-hidden size={18} />{t.summaryLabel}</p>
          <h2 id="sum" className="mt-2 text-h2 font-semibold">{t.panelTitle(fmt.date('2026-12-14'))}</h2>
          <Summary />
          <p className="mt-3 text-meta text-ink-2">{t.aiNote}</p>
          <div className="mt-3 flex flex-wrap items-center justify-between gap-x-3 border-t border-line pt-2">
            <span className="py-2 text-meta text-ink-2">{t.source(l(LAB), fmt.int(1))}</span>
            <button type="button" onClick={() => nav.go({ name: 'doc', id: 'd01' })} className="inline-flex min-h-12 items-center gap-1.5 text-meta font-semibold underline underline-offset-4">
              {t.openReport}<ExternalLink aria-hidden size={18} className="rtl:-scale-x-100" />
            </button>
          </div>
        </section>
      )}
      {a1c && (
        <Card as="section" className="mb-2 px-4 py-4">
          <h2 className="text-meta font-medium text-ink-2">{t.trendTitle('HbA1c')}</h2>
          <p className="mt-1 text-value font-semibold"><Val v={a1c.value} unit={a1c.unit} digits={a1c.dp} /></p>
          <div className="mt-1"><ChangeLine r={a1c} /></div>
          <div className="mt-2"><StatusTag r={a1c} /></div>
          <div className="mt-4"><TrendChart points={a1c.history} range={a1c.range} unit={a1c.unit} name="HbA1c" dp={a1c.dp} /></div>
        </Card>
      )}
      {[...byDate.entries()].sort((x, y) => y[0].localeCompare(x[0])).map(([date, rs]) => (
        <section key={date}>
          <SectionHead title={t.resultsOn(fmt.date(date))} count={t.resultsN(fmt.int(rs.length))} />
          <p className="-mt-2 mb-3 text-meta text-ink-2">{lx(st.docs.find((d) => d.id === rs[0].doc)?.source)}</p>
          <ul className="space-y-3">
            {rs.map((r) => (
              <li key={r.id}>
                <button type="button" onClick={() => nav.go({ name: 'lab', id: r.id })}
                  className="flex w-full items-start gap-3 rounded-card border border-line bg-card px-4 py-4 text-start active:bg-tint">
                  <span className="min-w-0 flex-1">
                    <span className="block text-lead font-semibold">{l(r.name)}</span>
                    {lang === 'ar' && r.name.ar !== r.en && <bdi dir="ltr" className="block text-meta text-ink-2">{r.en}</bdi>}
                    <span className="mt-0.5 block text-meta text-ink-2">{t.labRange}: <RangeText r={r.range} unit={r.unit} /></span>
                    <span className="mt-2 block"><StatusTag r={r} /></span>
                  </span>
                  <span className="text-h1 font-semibold"><Val v={r.value} digits={r.dp} /></span>
                  <Fwd className="mt-1 text-ink-2" />
                </button>
              </li>
            ))}
          </ul>
        </section>
      ))}
    </>
  )
}

// ---------------------------------------------------------------- medicines
function Meds() {
  const { t, fmt, lx, l, tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, self, short } = usePerson()
  const all = st.meds.filter((m) => m.person === p.id)
  const meds = all.filter((m) => !m.stopped)
  const stopped = all.filter((m) => m.stopped)
  const rx = meds.filter((m) => m.by === 'doctor').length
  return (
    <>
      {meds.length > 0
        ? <h2 className="text-h2 font-semibold">{t.medsCount(self, fmt.int(meds.length), fmt.int(rx), fmt.int(meds.length - rx), short)}</h2>
        : <p className="text-body text-ink-2">{tr('No medicines in the record.', 'لا توجد أدوية في السجل.')}</p>}
      <ul className="mt-4 space-y-3">
        {meds.map((m) => (
          <li key={m.id}>
            <button type="button" onClick={() => nav.go({ name: 'med', id: m.id })} className="flex w-full items-start gap-3 rounded-card border border-line bg-card px-4 py-4 text-start active:bg-tint">
              <span className="min-w-0 flex-1">
                <bdi dir="ltr" className="block text-lead font-semibold">{m.name}</bdi>
                <span className="mt-0.5 block text-body">{lx(m.dose)}</span>
                {m.printed && <span className="mt-1 block text-meta text-ink-2">{t.printedOnRx('')}<bdi dir="ltr">{m.printed}</bdi></span>}
                <span className="mt-1 block text-meta text-ink-2">{m.by === 'self' ? t.addedBy(self, short) : t.rxBy(l(m.prescriber!), fmt.date(m.date!))}</span>
                {m.supply && <span className="mt-2 block rounded-lg bg-tint px-3 py-2 text-meta">{t.supply(fmt.dayMonth(supplyEnds(m.supply)), fmt.int(m.supply.days), fmt.dayMonth(m.supply.start))}</span>}
              </span>
              <Fwd className="mt-1 text-ink-2" />
            </button>
          </li>
        ))}
      </ul>
      <Button icon={Plus} className="mt-4 w-full" onClick={() => nav.go({ name: 'med-edit' })}>{tr('Add a medicine by hand', 'إضافة دواء يدويًا')}</Button>
      {stopped.length > 0 && (
        <>
          <SectionHead title={tr('Stopped', 'أُوقفت')} />
          <RowGroup>{stopped.map((m) => <Row key={m.id} title={<bdi dir="ltr">{m.name}</bdi>} meta={tr(`Stopped on ${fmt.date(m.stopped!.at)}`, `أُوقف في ${fmt.date(m.stopped!.at)}`)} onClick={() => nav.go({ name: 'med', id: m.id })} />)}</RowGroup>
        </>
      )}
    </>
  )
}

// ---------------------------------------------------------------- timeline
function Timeline() {
  const { t, fmt, l, tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const [q, setQ] = useState('')
  const [f, setF] = useState<DocKind | 'all'>('all')
  const docs = st.docs.filter((d) => d.person === p.id).sort((a, b) => b.date.localeCompare(a.date))
  const filters: [DocKind | 'all', string][] = [['all', t.fAll], ['lab', t.fLab], ['prescription', t.fRx], ['visit', t.fVisit], ['imaging', t.fImaging], ['ecg', t.fEcg], ['other', t.fOther]]
  const qq = q.trim().toLowerCase()
  const list = docs.filter((d) => (f === 'all' || d.kind === f || (f === 'visit' && d.kind === 'discharge')) && (!qq || [d.title.en, d.title.ar, d.source.en, d.source.ar, ...(d.values ?? []).map((v) => v.label)].some((s) => s.toLowerCase().includes(qq))))
  const jobs = st.jobs.filter((j) => j.person === p.id && (j.stage !== 'check'))
  return (
    <>
      {jobs.length > 0 && (
        <section className="mb-5">
          <h2 className="mb-3 text-h2 font-semibold">{tr('Adding now', 'تُضاف الآن')}</h2>
          <RowGroup>{jobs.map((j) => <Row key={j.id} icon={FileText} title={j.title} badge={<span className="text-meta font-semibold">{j.stage === 'failed' ? tr('Try again', 'أعد المحاولة') : j.stage === 'waiting' ? tr('Waiting for a connection', 'بانتظار الاتصال') : j.stage === 'sending' ? tr('Uploading', 'جارٍ الرفع') : tr('Reading', 'جارٍ القراءة')}</span>} onClick={() => nav.go({ name: 'job', id: j.id })} />)}</RowGroup>
        </section>
      )}
      <label className="flex min-h-12 items-center gap-2 rounded-full border border-field bg-card px-4">
        <Search aria-hidden size={20} className="shrink-0 text-ink-2" />
        <span className="sr-only">{t.searchRecords}</span>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder={t.searchRecords} type="search"
          className="min-h-12 min-w-0 flex-1 bg-transparent text-body outline-none placeholder:text-ink-2" />
        {q && <button type="button" onClick={() => setQ('')} aria-label={t.clearSearch} className="-me-2 grid size-12 place-items-center"><X aria-hidden size={20} /></button>}
      </label>
      <div data-scroll-x className="-mx-5 mt-3 flex gap-2 overflow-x-auto px-5 pb-1">
        {filters.map(([id, label]) => (
          <button key={id} type="button" aria-pressed={f === id} onClick={() => setF(id)}
            className={cx('min-h-12 shrink-0 rounded-full border px-4 text-body', f === id ? 'border-ink bg-ink font-semibold text-on-ink' : 'border-field bg-card font-medium')}>
            {label}
          </button>
        ))}
      </div>
      <SectionHead title={t.recordsN(fmt.int(docs.length))} />
      {list.length === 0 ? (
        <Card className="px-4 py-6 text-center">
          <p className="text-body">{t.noMatch(q || filters.find((x) => x[0] === f)![1])}</p>
          <Button className="mt-4" onClick={() => { setQ(''); setF('all') }}>{t.clearSearch}</Button>
        </Card>
      ) : (
        <RowGroup>
          {list.map((d) => <Row key={d.id} icon={KIND_ICON[d.kind]} title={l(d.title)} meta={`${l(d.source)} · ${fmt.date(d.date)}`} onClick={() => nav.go({ name: 'doc', id: d.id })} />)}
        </RowGroup>
      )}
      <SectionHead title={tr('Also in the record', 'أيضًا في السجل')} />
      <RowGroup>
        <Row icon={ShieldAlert} title={tr('Allergies and conditions', 'الحساسية والحالات الصحية')} onClick={() => nav.go({ name: 'allergies' })} />
        <Row icon={CalendarDays} title={tr('Appointments', 'المواعيد')} onClick={() => nav.go({ name: 'appts' })} />
        <Row icon={ListChecks} title={tr('Record summary', 'ملخص السجل')} meta={tr('Every line with its source', 'كل سطر مع مصدره')} onClick={() => nav.go({ name: 'summary' })} />
      </RowGroup>
    </>
  )
}
