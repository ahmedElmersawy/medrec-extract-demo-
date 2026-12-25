import { ClipboardList, FileText, FlaskConical, FolderOpen, HeartPulse, Hospital, Image, Loader, Mic, Pill, RotateCw, ScanLine, TriangleAlert, type LucideIcon } from 'lucide-react'
import { Header, Page } from '../chrome'
import { supplyEnds, TODAY, type DocKind } from '../data'
import { useT } from '../i18n'
import { useNav } from '../nav'
import { useStore, type Job } from '../store'
import { Badge, Button, Card, Notice, Row, RowGroup, SectionHead, StatusTag, usePerson, Val } from '../ui'

export const KIND_ICON: Record<DocKind, LucideIcon> = { lab: FlaskConical, prescription: Pill, visit: FileText, discharge: Hospital, imaging: Image, ecg: HeartPulse, other: ScanLine }

export function Home() {
  const { p, self, short } = usePerson()
  const st = useStore()
  const has = st.docs.some((d) => d.person === p.id) || st.jobs.some((j) => j.person === p.id) || st.visits.some((v) => v.person === p.id)
  return (
    <>
      <Header />
      <Page>{has ? <PersonHome /> : <EmptyRecord self={self} short={short} />}</Page>
    </>
  )
}

export function EmptyRecord({ self, short }: { self: boolean; short: string }) {
  const { t, tr } = useT()
  const nav = useNav()
  const st = useStore()
  return (
    <>
      <Card className="mt-4 px-5 py-8 text-center">
        <FolderOpen aria-hidden size={40} className="mx-auto text-ink-2" />
        <h1 className="mt-4 text-h2 font-semibold">{t.emptyHome(self, short)}</h1>
        <p className="mt-2 text-body text-ink-2">{t.emptyHint}</p>
        <Button variant="primary" className="mt-6 w-full" onClick={() => nav.openSheet('add')}>{t.addDoc}</Button>
        <Button className="mt-3 w-full" icon={Mic} onClick={() => nav.go({ name: 'consent' })}>{t.recordVisit}</Button>
      </Card>
      {self && !st.account.sample && (
        <Card className="mt-4 px-5 py-5">
          <h2 className="text-lead font-semibold">{tr('Try Medora with a sample record', 'جرّب ميدورا بسجل تجريبي')}</h2>
          <p className="mt-1 text-body text-ink-2">{tr('A made-up record for Nadia Al-Mansoor, so you can see how Medora works. It is marked as a sample everywhere and you can remove it in one tap.', 'سجل غير حقيقي باسم نادية المنصور لترى كيف يعمل ميدورا. يظهر عليه أنه تجريبي في كل مكان، ويمكنك حذفه بلمسة واحدة.')}</p>
          <Button className="mt-4 w-full" onClick={st.loadSample}>{tr('Open the sample record', 'فتح السجل التجريبي')}</Button>
        </Card>
      )}
    </>
  )
}

export function SampleStrip() {
  const { tr } = useT()
  const st = useStore()
  const nav = useNav()
  if (!st.account.sample) return null
  return (
    <div className="mb-4 flex flex-wrap items-center gap-x-2 rounded-card bg-tint px-4 py-1">
      <span className="py-2 text-body font-semibold">{tr('Sample record, not a real person', 'سجل تجريبي، ليس لشخص حقيقي')}</span>
      <span aria-hidden>·</span>
      <button type="button" onClick={() => { st.removeSample(); nav.showToast(tr('Sample record removed', 'حُذف السجل التجريبي'), () => st.loadSample()) }}
        className="min-h-12 min-w-12 px-1 text-body font-semibold underline underline-offset-4">{tr('Remove it', 'حذفه')}</button>
    </div>
  )
}

export function JobRow({ j }: { j: Job }) {
  const { tr } = useT()
  const nav = useNav()
  const stage = {
    waiting: [tr('Waiting for a connection', 'بانتظار الاتصال'), Loader, 'tint'],
    sending: [tr('Uploading', 'جارٍ الرفع'), Loader, 'tint'],
    reading: [tr('Reading', 'جارٍ القراءة'), Loader, 'tint'],
    check: [tr('Needs your check', 'تحتاج مراجعتك'), FileText, 'warn'],
    failed: [tr('Try again', 'أعد المحاولة'), RotateCw, 'err'],
  }[j.stage] as [string, LucideIcon, 'tint' | 'warn' | 'err']
  const sub = j.stage === 'check' ? tr('Not in the record until you check it', 'لا يُضاف إلى السجل قبل مراجعتك')
    : j.stage === 'failed' ? tr("Medora couldn't read it", 'لم يتمكن ميدورا من قراءته')
      : j.stage === 'waiting' ? tr('It will send when you are back online', 'سيُرسل عند عودة الاتصال')
        : tr('You can keep using Medora', 'يمكنك متابعة استخدام ميدورا')
  return <Row icon={KIND_ICON[j.kind]} title={j.title} meta={sub} badge={j.stage === 'waiting' ? undefined : <Badge tone={stage[2]}>{stage[0]}</Badge>} onClick={() => nav.go({ name: j.stage === 'check' ? 'check' : 'job', id: j.id })} />
}

function addDays(iso: string, n: number) { const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10) }

function PersonHome() {
  const { t, fmt, l, lx, tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, self, short } = usePerson()
  const next = st.appts.filter((a) => a.person === p.id && a.date >= TODAY).sort((a, b) => a.date.localeCompare(b.date))[0]
  const jobs = st.jobs.filter((j) => j.person === p.id)
  const visitsToCheck = st.visits.filter((v) => v.person === p.id && v.status !== 'saved')
  const ending = st.meds.filter((m) => m.person === p.id && m.supply && !m.stopped && supplyEnds(m.supply) >= TODAY && supplyEnds(m.supply) <= addDays(TODAY, 14))
  const results = st.results(p.id)
  const critical = results.filter((r) => r.critical)
  const latestDate = results.map((r) => r.history.at(-1)!.date).sort().at(-1)
  const latest = results.filter((r) => r.history.at(-1)!.date === latestDate)
  const docs = st.docs.filter((d) => d.person === p.id).sort((a, b) => b.date.localeCompare(a.date))
  const allergies = st.allergies.filter((a) => a.person === p.id)
  const docTitle = (id?: string) => { const d = st.docs.find((x) => x.id === id); return d ? t.fromDoc(l(d.title), fmt.date(d.date)) : tr('Added by hand', 'أُضيف يدويًا') }
  const rx = (name: string, end: string) => { const [a, b] = t.rxCovers('\u0000', end).split('\u0000'); return <>{a}<bdi dir="ltr">{name}</bdi>{b}</> }
  return (
    <>
      <h1 className="sr-only">{t.tabHome}</h1>
      <SampleStrip />
      {critical.map((r) => (
        <div key={r.id} className="mb-4"><Notice tone="err" icon={TriangleAlert} title={t.critical}>{l(r.name)}: <Val v={r.value} unit={r.unit} digits={r.dp} />. {tr('The lab marked this result critical.', 'علّم المختبر هذه النتيجة بأنها حرجة.')}</Notice></div>
      ))}

      {/* 1. Next visit */}
      {next ? (
        <section aria-labelledby="next" className="rounded-hero border border-hero-line bg-hero px-5 pb-5 pt-5 text-white">
          <p id="next" className="text-meta font-medium text-white/85">{t.nextVisit}</p>
          <h2 className="mt-1 text-h1 font-semibold">{lx(next.doctor)}</h2>
          <p className="mt-0.5 text-lead">{fmt.weekday(next.date)}{next.time && <>, <bdi dir="ltr" className="num">{next.time}</bdi></>}</p>
          <p className="mt-3 text-body text-white/90">{t.nextVisitBody(self, short)}</p>
          <Button variant="onDark" icon={ClipboardList} className="mt-5 w-full" onClick={() => nav.go({ name: 'brief-new', id: next.id })}>{t.prepareSummary}</Button>
        </section>
      ) : (
        <Card className="px-4 py-4">
          <p className="text-body text-ink-2">{tr('No visit is planned.', 'لا توجد زيارة مخطط لها.')}</p>
          <Button className="mt-3 w-full" onClick={() => nav.setTab('records', { name: 'appt-edit' })}>{tr('Add an appointment', 'إضافة موعد')}</Button>
        </Card>
      )}

      {/* 2. Anything needing attention, including documents being added */}
      {(critical.length + visitsToCheck.length + ending.length + jobs.length > 0) && (
        <>
          <SectionHead title={t.attention} />
          <RowGroup>
            {jobs.map((j) => <JobRow key={j.id} j={j} />)}
            {visitsToCheck.map((v) => (
              <Row key={v.id} icon={FileText} title={t.visitNoteFrom(lx(v.doctor))}
                meta={`${fmt.date(v.date)} · ${v.status === 'preparing' ? tr('The note is being prepared', 'جارٍ إعداد الملاحظة') : v.status === 'failed' ? tr("The note couldn't be prepared. The audio is kept.", 'تعذّر إعداد الملاحظة. التسجيل محفوظ.') : t.notInRecordYet}`}
                badge={<Badge tone={v.status === 'failed' ? 'err' : v.status === 'preparing' ? 'tint' : 'warn'}>{v.status === 'failed' ? tr('Try again', 'أعد المحاولة') : v.status === 'preparing' ? tr('Preparing', 'جارٍ الإعداد') : t.needsCheck}</Badge>}
                onClick={() => nav.setTab('visits', { name: 'visit', id: v.id })} />
            ))}
            {ending.map((m) => (
              <Row key={m.id} icon={Pill} title={rx(m.name, fmt.dayMonth(supplyEnds(m.supply!)))}
                meta={t.rxCoversFrom(fmt.dayMonth(m.supply!.start), fmt.int(m.supply!.days))} onClick={() => nav.setTab('records', { name: 'med', id: m.id })} />
            ))}
          </RowGroup>
        </>
      )}

      {/* 3. Allergies */}
      <SectionHead title={t.allergies} action={tr('See all', 'عرض الكل')} onAction={() => nav.setTab('records', { name: 'allergies' })} />
      {allergies.length ? (
        <RowGroup>
          {allergies.map((a) => <Row key={a.id} title={t.allergyLine(lx(a.name), lx(a.reaction))} meta={docTitle(a.doc)} onClick={() => nav.setTab('records', { name: 'allergies' })} />)}
        </RowGroup>
      ) : <p className="text-body text-ink-2">{tr('No allergies in the record.', 'لا توجد حساسية في السجل.')}</p>}

      {/* 4. Record a visit: the one filled button */}
      <div className="mt-8">
        <Button variant="primary" icon={Mic} className="w-full" onClick={() => nav.go({ name: 'consent' })}>{t.recordVisit}</Button>
        <p className="mt-2 text-center text-meta text-ink-2">{t.recordHint}</p>
      </div>

      {/* 5. Latest results */}
      {latest.length > 0 && (
        <>
          <SectionHead title={t.latestResults} action={t.seeAllResults} onAction={() => nav.setTab('records', { name: 'records', seg: 'labs' })} />
          <p className="-mt-2 mb-3 text-meta text-ink-2">{lx(st.docs.find((d) => d.id === latest[0].doc)?.source)} · {fmt.date(latestDate!)}</p>
          <RowGroup>
            {latest.map((r) => (
              <Row key={r.id} title={l(r.name)} sub={<span className="text-lead font-semibold text-ink"><Val v={r.value} unit={r.unit} digits={r.dp} /></span>}
                badge={<StatusTag r={r} />} onClick={() => nav.setTab('records', { name: 'lab', id: r.id })} />
            ))}
          </RowGroup>
        </>
      )}

      {/* 6. Recent documents */}
      {docs.length > 0 && (
        <>
          <SectionHead title={t.recentDocs} action={t.viewAll} onAction={() => nav.setTab('records', { name: 'records', seg: 'timeline' })} />
          <RowGroup>
            {docs.slice(0, 3).map((d) => <Row key={d.id} icon={KIND_ICON[d.kind]} title={l(d.title)} meta={`${l(d.source)} · ${fmt.date(d.date)}`} onClick={() => nav.setTab('records', { name: 'doc', id: d.id })} />)}
          </RowGroup>
        </>
      )}
    </>
  )
}
