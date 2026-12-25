// Stage 5: Medical Share & Packet (was "Doctor Brief"). Two outputs from one flow, both made by code from the
// checked record (no AI):
//   Quick visit brief: one page for a clinic visit.
//   Full medical packet: a cover sheet plus the original documents in a date range, for a hospital, ER or specialist.
// Screens: set up (@11) → check the draft (@12) → share, QR and download (@13) → the read-only page (doctor.html, @14).
// Nothing is shared until the person ticks that they checked it. Links expire, can be turned off, and log each opening.
import { Copy, FileArchive, Link2, Plus, Printer, Share2, Trash2, TriangleAlert } from 'lucide-react'
import QRCode from 'qrcode'
import { useEffect, useMemo, useState } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { BriefPage, linkStatus, makeLink, revokeLink, type BriefContent, type PacketDoc } from '../briefdoc'
import { BackHeader, Page } from '../chrome'
import { addDays, status, TODAY, type DocKind } from '../data'
import { useT } from '../i18n'
import { coverHtml, docFiles, download, makeZip, sizeText, toDataUrl, type PacketFile } from '../lib/packet'
import { useNav, useQuestions } from '../nav'
import { uid, useStore, type Brief, type BriefLink, type Doc, type ErInfo, type Expiry, type State } from '../store'
import { Button, Card, Choice, cx, Field, Loading, Notice, Row, RowGroup, SectionHead, Switch, Tick, usePerson } from '../ui'

const rangeStr = (r: import('../data').Range) => (r.lo !== undefined && r.hi !== undefined ? `${r.lo}–${r.hi}` : r.lt !== undefined ? `< ${r.lt}` : r.ge !== undefined ? `≥ ${r.ge}` : r.lo !== undefined ? `≥ ${r.lo}` : r.hi !== undefined ? `≤ ${r.hi}` : '')
const lower = (x: string) => (/^[A-Z][a-z]/.test(x) ? x[0].toLowerCase() + x.slice(1) : x)
const asL = (x: string | { en: string; ar: string }) => (typeof x === 'string' ? { en: x, ar: x } : x)
const KINDS: DocKind[] = ['lab', 'imaging', 'ecg', 'visit', 'discharge', 'prescription', 'other']
/** The packet goes inside one encrypted link; past this the link can't be made (it can still be downloaded). */
const LINK_LIMIT = 20 * 1_048_576
const isPacket = (b: Pick<Brief, 'type'>) => b.type === 'packet'

/** The dates a brief covers, both ends included: the person's own dates, or the last N days (0 = all dates). */
export const span = (b: { days: number; from?: string; to?: string }): [string, string] => (b.from && b.to ? [b.from, b.to] : [b.days ? addDays(TODAY, -b.days) : '', '9999'])

/** Documents of one person from a date range, of the chosen kinds, newest first. */
export const packetDocs = (docs: Doc[], person: string, range: [string, string], kinds: DocKind[]) => {
  const [since, until] = range
  return docs.filter((d) => d.person === person && d.date >= since && d.date <= until && kinds.includes(d.kind)).sort((a, b) => b.date.localeCompare(a.date))
}

/** The packet's documents: those in the dates and kinds, plus the newest ECG, discharge summaries and the signed
 * wishes form when the person asked for them, whatever their dates. Newest first, each once. */
export const packetPick = (docs: Doc[], person: string, range: [string, string], kinds: DocKind[], extra: { lastEcg?: boolean; discharge?: boolean; wishes?: string }) => {
  const mine = docs.filter((d) => d.person === person)
  const ecg = extra.lastEcg ? mine.filter((d) => d.kind === 'ecg').sort((a, b) => b.date.localeCompare(a.date))[0] : undefined
  const all = [...packetDocs(docs, person, range, kinds), ...(ecg ? [ecg] : []), ...(extra.discharge ? mine.filter((d) => d.kind === 'discharge') : []), ...mine.filter((d) => d.id === extra.wishes)]
  return all.filter((d, i) => all.findIndex((x) => x.id === d.id) === i).sort((a, b) => b.date.localeCompare(a.date))
}

// Found by name only, to put them first for the emergency team; nothing is said about them.
const THIN = /warfarin|coumadin|marevan|apixaban|eliquis|rivaroxaban|xarelto|dabigatran|pradaxa|edoxaban|lixiana|savaysa|heparin|enoxaparin|clexane|lovenox|tinzaparin|fondaparinux|clopidogrel|plavix|ticagrelor|brilinta|prasugrel|effient|aspirin|aspocid/i
const INSULIN = /insulin|glargine|lantus|toujeo|basaglar|detemir|levemir|degludec|tresiba|aspart|novorapid|novolog|fiasp|lispro|humalog|glulisine|apidra|mixtard|humulin|novomix|ryzodeg/i
export const alertOf = (name: string): 'thin' | 'insulin' | undefined => (THIN.test(name) ? 'thin' : INSULIN.test(name) ? 'insulin' : undefined)

type Period = '30' | '90' | '365' | '0' | 'custom'
/** Checks the person's own dates; returns the message to show, or nothing when they are fine. */
const dateProblem = (from: string, to: string, tr: (en: string, ar: string) => string) =>
  !from || !to ? tr('Choose both dates.', 'اختر التاريخين.')
    : from > to ? tr('The first date must be before the second.', 'يجب أن يكون التاريخ الأول قبل الثاني.')
      : from > TODAY ? tr('The first date has not come yet.', 'التاريخ الأول لم يأتِ بعد.')
        : undefined

export function buildContent(s: State & { results: (p: string) => import('../data').Result[] }, b: Brief, files?: Map<string, PacketFile[]>): BriefContent {
  const p = s.people.find((x) => x.id === b.person)!
  const [since, until] = span(b)
  const inSpan = (d: string) => d >= since && d <= until
  const appt = s.appts.find((a) => a.id === b.appt)
  const docOf = (id?: string) => s.docs.find((x) => x.id === id)
  const docT = (id?: string) => { const d = docOf(id); return d ? `${d.title.en} (${d.date})` : 'Added by the patient' }
  const latest = new Map<string, ReturnType<typeof s.results>[number]>()
  // The newest reading inside the dates. An older reading keeps its own value and document, not the newer printed flag.
  for (const r of s.results(b.person)) {
    const pt = [...r.history].reverse().find((h) => inSpan(h.date))
    if (pt) latest.set(r.en, pt.doc === r.doc ? r : { ...r, value: pt.value, doc: pt.doc, flag: null })
  }
  const packet = isPacket(b)
  const er = p.er
  const docs: PacketDoc[] | undefined = packet ? (b.docs ?? []).map((id) => docOf(id)).filter((d): d is Doc => !!d).map((d) => ({
    id: d.id, title: d.title, kind: d.kind, date: d.date, source: d.source, pages: d.pages,
    why: d.id === er?.wishesDoc ? 'wishes' as const : inSpan(d.date) ? undefined : d.kind === 'ecg' ? 'ecg' as const : d.kind === 'discharge' ? 'discharge' as const : undefined,
    attached: files ? (files.get(d.id)?.length ?? 0) > 0 : Boolean(d.sampleImage || d.pagesKey),
  })) : undefined
  return {
    made: new Date().toISOString(), lang: b.lang, person: p.name, born: p.born, days: b.days, from: b.from, to: b.to, draft: !b.checked, type: packet ? 'packet' : 'brief',
    bloodType: packet ? p.bloodType?.trim() || undefined : undefined, emergency: packet && p.emergency && (p.emergency.name.trim() || p.emergency.phone.trim()) ? p.emergency : undefined, docs,
    off: (['allergies', 'meds', 'labs', 'visits'] as const).filter((k) => !b.include[k]),
    alert: packet && b.include.meds ? s.meds.filter((m) => m.person === b.person && !m.stopped).flatMap((m) => { const what = alertOf(m.name); return what ? [{ name: m.name, dose: asL(m.dose), what }] : [] }) : undefined,
    er: packet && er ? (({ wishesDoc: _w, ...rest }) => rest)(er) : undefined,
    appt: appt && !packet ? { doctor: asL(appt.doctor), date: appt.date } : undefined,
    allergies: b.include.allergies ? s.allergies.filter((a) => a.person === b.person).map((a) => { const n = asL(a.name), r = asL(a.reaction); return { en: `${n.en}${r.en ? ` (${r.en})` : ''}`, ar: `${n.ar}${r.ar ? ` (${r.ar})` : ''}` } }) : [],
    conditions: b.include.allergies ? s.conditions.filter((c) => c.person === b.person).map((c) => asL(c.name)) : [],
    meds: b.include.meds ? s.meds.filter((m) => m.person === b.person && !m.stopped).map((m) => ({ name: m.name, dose: asL(m.dose), source: m.by === 'self' ? 'Added by the patient' : docT(m.doc), since: packet ? m.date ?? docOf(m.doc)?.date : undefined })) : [],
    labs: b.include.labs ? [...latest.values()].map((r) => ({ name: r.name, value: String(r.value.toFixed(r.dp)), unit: r.unit, range: rangeStr(r.range), flag: r.flag, date: docOf(r.doc)?.date ?? '', status: Object.keys(r.range).length ? status(r) : null, source: docT(r.doc) })) : [],
    visits: b.include.visits ? s.visits.filter((v) => v.person === b.person && v.status === 'saved' && inSpan(v.date)).map((v) => { const d = asL(v.doctor); const said = v.sections.find((x) => x.id === 'said')?.lines.map((l) => asL(l.text)) ?? []; return { en: `${v.date} · ${d.en}${said.length ? ': ' + said.map((x) => x.en).join(' ') : ''}`, ar: `${v.date} · ${d.ar}${said.length ? ': ' + said.map((x) => x.ar).join(' ') : ''}` } }) : [],
    questions: b.questions.filter((q) => q.selected && q.text.trim()).map((q) => q.text.trim()), note: b.note,
  }
}

function useTr() {
  const { tr } = useT()
  return {
    title: tr('Medical Share & Packet', 'المشاركة الطبية والملف الكامل'),
    brief: tr('Quick visit brief', 'ملخص سريع للزيارة'),
    packet: tr('Full medical packet', 'ملف طبي كامل'),
    kind: (k: DocKind) => ({ lab: tr('Lab reports', 'تقارير المختبر'), imaging: tr('Imaging reports', 'تقارير الأشعة'), visit: tr('Visit summaries', 'ملخصات الزيارات'), discharge: tr('Hospital discharge summaries', 'ملخصات الخروج من المستشفى'), ecg: tr('ECGs (heart tracings)', 'تخطيطات القلب (ECG)'), prescription: tr('Prescriptions', 'الوصفات'), other: tr('Other documents', 'مستندات أخرى') })[k],
    expiry: (e: Expiry): [Expiry, string, string?] => ({
      '24h': ['24h', tr('24 hours', '24 ساعة')] as [Expiry, string],
      '7d': ['7d', tr('7 days', '7 أيام')] as [Expiry, string],
      once: ['once', tr('One opening only', 'فتح مرة واحدة فقط'), tr('It stops working after the first opening', 'يتوقف عن العمل بعد أول فتح')] as [Expiry, string, string],
      manual: ['manual', tr('Until I turn it off', 'حتى أوقفه بنفسي'), tr('At most 90 days', '90 يومًا كحد أقصى')] as [Expiry, string, string],
    })[e],
  }
}

/** The kind picker at the top of the set-up screen. */
function TypeSwitch({ value, onChange }: { value: 'brief' | 'packet'; onChange: (v: 'brief' | 'packet') => void }) {
  const { tr } = useT()
  const W = useTr()
  return (
    <div role="radiogroup" aria-label={tr('What to make', 'ما الذي تريد إعداده')} className="mt-4 flex gap-1 rounded-full border border-line bg-card p-1">
      {(['brief', 'packet'] as const).map((id) => (
        <button key={id} type="button" role="radio" aria-checked={value === id} onClick={() => onChange(id)}
          className={cx('min-h-12 flex-1 rounded-full px-2 py-2 text-body leading-tight', value === id ? 'bg-accent font-semibold text-white' : 'font-medium text-ink-2 active:bg-tint')}>
          {id === 'brief' ? W.brief : W.packet}
        </button>
      ))}
    </div>
  )
}

// ---------------------------------------------------------------- @11 set up
export function BriefNew({ appt, from }: { appt?: string; from?: string }) {
  const { tr, lx, fmt } = useT()
  const W = useTr()
  const nav = useNav()
  const st = useStore()
  const qs = useQuestions()
  const { p, short } = usePerson()
  const appts = st.appts.filter((a) => a.person === p.id).sort((a, b) => a.date.localeCompare(b.date))
  const [type, setType] = useState<'brief' | 'packet'>('brief')
  const [apptId, setApptId] = useState(appt ?? appts[0]?.id ?? 'none')
  const [lang, setLang] = useState<Brief['lang']>('en')
  const [days, setDays] = useState<Period>('90')
  const [pdays, setPdays] = useState<Period>('365')
  const [dFrom, setDFrom] = useState(addDays(TODAY, -30))
  const [dTo, setDTo] = useState(TODAY)
  const [inc, setInc] = useState({ allergies: true, meds: true, labs: true, visits: true })
  const [kinds, setKinds] = useState<DocKind[]>(['lab', 'imaging', 'visit'])
  const [expiry, setExpiry] = useState<Expiry>('24h')
  const [blood, setBlood] = useState(p.bloodType ?? '')
  const [eName, setEName] = useState(p.emergency?.name ?? '')
  const [ePhone, setEPhone] = useState(p.emergency?.phone ?? '')
  const [note, setNote] = useState('')
  const [er, setEr] = useState(() => ({ implants: '', surgeries: '', pregnant: '' as '' | 'yes' | 'no', baseline: '', language: '', insurance: '', dName: '', dPhone: '', cName: '', cRel: '', cPhone: '', wishes: 'none', ...((e) => e ? { implants: e.implants ?? '', surgeries: e.surgeries ?? '', pregnant: e.pregnant ?? '', baseline: e.baseline ?? '', language: e.language ?? '', insurance: e.insurance ?? '', dName: e.doctor?.name ?? '', dPhone: e.doctor?.phone ?? '', cName: e.decider?.name ?? '', cRel: e.decider?.relation ?? '', cPhone: e.decider?.phone ?? '', wishes: e.wishesDoc ?? 'none' } : {})(p.er) }))
  const erSet = (k: keyof typeof er) => (v: string) => setEr((o) => ({ ...o, [k]: v }))
  const [lastEcg, setLastEcg] = useState(true)
  const [discharge, setDischarge] = useState(true)
  // Questions start unselected: the person picks and edits each one.
  const suggested = st.results(p.id).filter((r) => status(r) !== 'within' || r.flag).map((r) => tr(`Can we talk about my ${lower(r.en)} of ${fmt.num(r.value, r.dp)} ${r.unit}?`, `هل يمكننا الحديث عن نتيجة ${r.name.ar} (${fmt.num(r.value, r.dp)} ${r.unit})؟`))
  const tests = st.visits.filter((v) => v.person === p.id && v.status === 'saved').flatMap((v) => v.sections.find((s) => s.id === 'tests')?.lines ?? []).map((x) => tr(`Is the test “${lx(x.text)}” still needed?`, `هل ما زال تحليل «${lx(x.text)}» مطلوبًا؟`))
  const [questions, setQuestions] = useState(() => [...qs.list.map((q) => q.text), ...suggested, ...tests].filter((x, i, a) => a.indexOf(x) === i).map((text) => ({ id: uid(), text, selected: false })))
  const [own, setOwn] = useState('')
  const packet = type === 'packet'
  const period = packet ? pdays : days
  const own_ = period === 'custom'
  const problem = own_ ? dateProblem(dFrom, dTo, tr) : undefined
  /** What goes on the brief: the person's own dates, or a number of days. */
  const when = (): Pick<Brief, 'days' | 'from' | 'to'> => (own_ ? { days: 0, from: dFrom, to: dTo } : { days: Number(period) as Brief['days'] })
  const range = span(when())
  const mine = st.docs.filter((d) => d.person === p.id).sort((a, b) => b.date.localeCompare(a.date))
  const chosen = packetPick(st.docs, p.id, range, kinds, { lastEcg, discharge, wishes: er.wishes === 'none' ? undefined : er.wishes })
  const count = (k: DocKind) => packetDocs(st.docs, p.id, range, [k]).length
  const saved = st.briefs.filter((b) => b.person === p.id).length
  /** What the person typed, without empty fields. */
  const erInfo = (): ErInfo => {
    const t = (x: string) => x.trim() || undefined
    return {
      implants: t(er.implants), surgeries: t(er.surgeries), pregnant: (er.pregnant || undefined) as ErInfo['pregnant'], baseline: t(er.baseline), language: t(er.language), insurance: t(er.insurance),
      doctor: er.dName.trim() || er.dPhone.trim() ? { name: er.dName.trim(), phone: er.dPhone.trim() } : undefined,
      decider: er.cName.trim() || er.cPhone.trim() ? { name: er.cName.trim(), relation: er.cRel.trim(), phone: er.cPhone.trim() } : undefined,
      wishesDoc: er.wishes === 'none' ? undefined : er.wishes,
    }
  }
  const make = () => {
    if (problem) { document.getElementById('own-dates')?.scrollIntoView({ block: 'center' }); return }
    const b: Brief = packet
      ? { id: uid(), person: p.id, created: new Date().toISOString(), lang, ...when(), note, include: inc, questions: [], checked: false, status: 'draft', links: [], type: 'packet', docs: chosen.map((d) => d.id), expiry, lastEcg, discharge }
      : { id: uid(), person: p.id, created: new Date().toISOString(), lang, ...when(), note, appt: apptId === 'none' ? undefined : apptId, include: inc, questions, checked: false, status: 'draft', links: [], type: 'brief', expiry: '7d' }
    st.set((o) => ({
      ...o, briefs: [...o.briefs, b],
      people: packet ? o.people.map((x) => (x.id === p.id ? { ...x, bloodType: blood.trim() || undefined, emergency: eName.trim() || ePhone.trim() ? { name: eName.trim(), phone: ePhone.trim() } : undefined, er: erInfo() } : x)) : o.people,
    }))
    nav.replace({ name: 'brief', id: b.id })
  }
  void from
  return (
    <>
      <BackHeader label={W.title} />
      <Page>
        <h1 className="text-h1 font-semibold">{W.title}</h1>
        <p className="mt-1 text-body text-ink-2">{tr(`Choose how much of ${short}'s record to share. Made from the documents you checked; you check it again before anyone sees it.`, `اختر مقدار ما تشاركه من سجل ${short}. يُعدّ من المستندات التي راجعتها، وتراجعه مرة أخرى قبل أن يراه أحد.`)}</p>
        <TypeSwitch value={type} onChange={setType} />
        <p className="mt-2 text-meta text-ink-2">{packet
          ? tr('For a hospital stay, the emergency room, surgery or a specialist: a cover sheet and the original documents.', 'لدخول المستشفى أو الطوارئ أو العمليات أو الأخصائي: صفحة غلاف والمستندات الأصلية.')
          : tr('For a clinic visit: one page the doctor can read in a minute.', 'لزيارة العيادة: صفحة واحدة يقرؤها الطبيب في دقيقة.')}</p>
        {saved > 0 && <Button variant="quiet" className="mt-2 -ms-2" onClick={() => nav.go({ name: 'briefs' })}>{tr(`Your shares so far (${saved})`, `ما شاركته حتى الآن (${fmt.int(saved)})`)}</Button>}

        {!packet && <Choice label={tr('For which visit?', 'لأي زيارة؟')} value={apptId} onChange={setApptId} options={[...appts.map((a): [string, string, string] => [a.id, lx(a.doctor), fmt.weekday(a.date)]), ['none', tr('No particular visit', 'ليست لزيارة محددة')]]} />}
        <Choice label={tr('Language', 'اللغة')} value={lang} onChange={setLang} options={[['en', 'English'], ['ar', 'العربية'], ['both', tr('Both, one after the other', 'كلتاهما، الواحدة تلو الأخرى')]]} />
        {(() => {
          const opts: [Period, string, string?][] = [['30', tr('The last 30 days', 'آخر 30 يومًا')], ['90', tr('The last 90 days', 'آخر 90 يومًا')], ['365', tr('The last 12 months', 'آخر 12 شهرًا')]]
          if (packet) opts.push(['0', tr('All dates', 'كل التواريخ')])
          opts.push(['custom', tr('Choose my own dates', 'اختيار تواريخ بنفسي')])
          return <Choice label={tr('Documents from', 'المستندات من')} value={period} onChange={packet ? setPdays : setDays} options={opts} />
        })()}
        {own_ && (
          <div id="own-dates">
            <Field label={tr('From', 'من')} type="date" value={dFrom} onChange={setDFrom} dir="ltr" />
            <Field label={tr('To', 'إلى')} type="date" value={dTo} onChange={setDTo} dir="ltr" error={problem} hint={tr('Both days are included.', 'يشمل اليومين.')} />
          </div>
        )}

        {packet && (
          <>
            <SectionHead title={tr('First on the cover, for the emergency team', 'أولًا في صفحة الغلاف، لفريق الطوارئ')} />
            <p className="text-meta text-ink-2">{tr('Allergies, and any blood thinners or insulin on the medicine list, go here from the documents. Everything you type below is marked as coming from you. All of it is optional.', 'تُوضع هنا الحساسية وأي مميعات للدم أو إنسولين في قائمة الأدوية، من المستندات. كل ما تكتبه أدناه يُذكر أنه منك. وكله اختياري.')}</p>
            <Field label={tr('Implants and devices', 'الأجهزة والزرعات في الجسم')} hint={tr('For example a pacemaker, stent, metal plate, pump or hearing implant.', 'مثل منظم ضربات القلب أو الدعامة أو الصفيحة المعدنية أو المضخة أو زراعة السمع.')} value={er.implants} onChange={erSet('implants')} dir="auto" autoComplete="off" />
            <Choice label={tr('Pregnant', 'الحمل')} value={er.pregnant || 'unsaid'} onChange={(v) => erSet('pregnant')(v === 'unsaid' ? '' : v)} options={[['unsaid', tr('Leave it off the cover', 'لا يُذكر في صفحة الغلاف')], ['yes', tr('Yes, pregnant', 'نعم، حامل')], ['no', tr('Not pregnant', 'لست حاملًا')]]} />
            <Field label={tr('Blood type', 'فصيلة الدم')} hint={tr('Only if you know it.', 'فقط إن كنت تعرفها.')} value={blood} onChange={setBlood} dir="ltr" autoComplete="off" />
            <Field label={tr('Emergency contact name', 'اسم جهة الاتصال للطوارئ')} value={eName} onChange={setEName} dir="auto" autoComplete="off" />
            <Field label={tr('Emergency contact phone', 'هاتف جهة الاتصال للطوارئ')} value={ePhone} onChange={setEPhone} type="tel" inputMode="tel" dir="ltr" autoComplete="off" />
            <Field label={tr('Who decides for me if I can’t', 'من يقرر عني إن لم أستطع')} hint={tr('The person you chose to make health decisions for you.', 'الشخص الذي اخترته ليتخذ القرارات الصحية عنك.')} value={er.cName} onChange={erSet('cName')} dir="auto" autoComplete="off" />
            {(er.cName.trim() || er.cRel || er.cPhone) && <>
              <Field label={tr('How they are related to you', 'صلة القرابة')} value={er.cRel} onChange={erSet('cRel')} dir="auto" autoComplete="off" />
              <Field label={tr('Their phone', 'هاتفه')} value={er.cPhone} onChange={erSet('cPhone')} type="tel" inputMode="tel" dir="ltr" autoComplete="off" />
            </>}
          </>
        )}

        <SectionHead title={packet ? tr('On the cover sheet', 'في صفحة الغلاف') : tr('What to include', 'ما الذي يُضمَّن')} />
        <Card className="divide-y divide-line">
          <Switch label={tr('Allergies and conditions', 'الحساسية والحالات الصحية')} on={inc.allergies} onChange={(v) => setInc({ ...inc, allergies: v })} />
          <Switch label={packet ? tr('Medicines, with the date prescribed', 'الأدوية مع تاريخ الوصف') : tr('Medicines', 'الأدوية')} on={inc.meds} onChange={(v) => setInc({ ...inc, meds: v })} />
          <Switch label={tr('Recent results', 'أحدث النتائج')} on={inc.labs} onChange={(v) => setInc({ ...inc, labs: v })} />
          <Switch label={tr('Recent visit notes', 'ملاحظات الزيارات الأخيرة')} on={inc.visits} onChange={(v) => setInc({ ...inc, visits: v })} />
        </Card>

        {packet && (
          <>
            <SectionHead title={tr('More about you (optional)', 'المزيد عنك (اختياري)')} />
            <Field label={tr('Past operations', 'العمليات السابقة')} hint={tr('What and when, if you remember.', 'ما هي ومتى، إن كنت تتذكر.')} value={er.surgeries} onChange={erSet('surgeries')} multiline dir="auto" />
            <Field label={tr('Your usual memory and getting about', 'ذاكرتك وحركتك المعتادة')} hint={tr('So the team can tell what is new. For example: walks with a stick, sometimes forgets names.', 'ليعرف الفريق ما الجديد. مثلًا: يمشي بعصا، وينسى الأسماء أحيانًا.')} value={er.baseline} onChange={erSet('baseline')} multiline dir="auto" />
            <Field label={tr('Usual doctor', 'الطبيب المعتاد')} value={er.dName} onChange={erSet('dName')} dir="auto" autoComplete="off" />
            <Field label={tr('Usual doctor’s phone', 'هاتف الطبيب المعتاد')} value={er.dPhone} onChange={erSet('dPhone')} type="tel" inputMode="tel" dir="ltr" autoComplete="off" />
            <Field label={tr('Language', 'اللغة')} hint={tr('For example: Arabic, needs an interpreter for English.', 'مثلًا: العربية، ويحتاج مترجمًا للإنجليزية.')} value={er.language} onChange={erSet('language')} dir="auto" autoComplete="off" />
            <Field label={tr('Insurance', 'التأمين')} hint={tr('Company and member number.', 'الشركة ورقم العضوية.')} value={er.insurance} onChange={erSet('insurance')} dir="auto" autoComplete="off" />

            <SectionHead title={tr('Original documents to attach', 'المستندات الأصلية المرفقة')} />
            <Card className="divide-y divide-line px-4">
              {KINDS.map((k) => <Tick key={k} label={W.kind(k)} sub={tr(`${count(k)} in this period`, `${fmt.int(count(k))} في هذه المدة`)} on={kinds.includes(k)} onChange={(v) => setKinds((o) => (v ? [...o, k] : o.filter((x) => x !== k)))} />)}
            </Card>
            <Card className="mt-3 divide-y divide-line px-4">
              <Tick label={tr('Always attach the newest ECG, whatever the dates', 'أرفق دائمًا أحدث تخطيط للقلب، أيًا كانت التواريخ')} sub={((e) => e ? `${lx(e.title)} · ${fmt.date(e.date)}` : tr('No ECG in the documents yet', 'لا يوجد تخطيط للقلب في المستندات بعد'))(mine.find((d) => d.kind === 'ecg'))} on={lastEcg} onChange={setLastEcg} />
              <Tick label={tr('Always attach hospital discharge summaries, whatever the dates', 'أرفق دائمًا ملخصات الخروج من المستشفى، أيًا كانت التواريخ')} sub={tr(`${mine.filter((d) => d.kind === 'discharge').length} in the documents`, `${fmt.int(mine.filter((d) => d.kind === 'discharge').length)} في المستندات`)} on={discharge} onChange={setDischarge} />
            </Card>
            <Choice label={tr('A form you signed about your wishes (optional)', 'نموذج وقّعته عن رغباتك (اختياري)')} value={er.wishes} onChange={erSet('wishes')} options={[['none', tr('None', 'لا يوجد')], ...mine.map((d): [string, string, string] => [d.id, lx(d.title), fmt.date(d.date)])]} />
            <p className="mt-1 text-meta text-ink-2">{tr('Only a form you already signed and added to your documents. Medora doesn’t write or explain these forms; the rules are different in each country and state.', 'فقط نموذج وقّعته وأضفته إلى مستنداتك. لا يكتب Medora هذه النماذج ولا يشرحها؛ فالقواعد تختلف من بلد لآخر ومن ولاية لأخرى.')}</p>
            <p className="mt-2 text-meta text-ink-2">{tr(`${chosen.length} documents chosen. You see the full list before anything is made.`, `اخترت ${fmt.int(chosen.length)} مستندات. سترى القائمة كاملة قبل إعداد أي شيء.`)}</p>

            <Choice label={tr('The link stops working after', 'يتوقف الرابط عن العمل بعد')} value={expiry} onChange={setExpiry} options={(['24h', '7d', 'once', 'manual'] as const).map(W.expiry)} />
          </>
        )}

        {!packet && (
          <>
            <SectionHead title={tr('Questions for the doctor', 'أسئلة للطبيب')} />
            <p className="text-meta text-ink-2">{tr('None are chosen yet. Tick the ones you want and change the words if you like.', 'لم يُختر أي منها بعد. اختر ما تريده وغيّر الكلمات إن شئت.')}</p>
            <Card className="mt-2 divide-y divide-line px-4">
              {questions.map((q) => (
                <div key={q.id} className="py-1">
                  <Tick label={q.text} on={q.selected} onChange={(v) => setQuestions((o) => o.map((x) => (x.id === q.id ? { ...x, selected: v } : x)))} />
                  {q.selected && <Field label={tr('Words', 'الصياغة')} value={q.text} onChange={(v) => setQuestions((o) => o.map((x) => (x.id === q.id ? { ...x, text: v } : x)))} dir="auto" />}
                </div>
              ))}
              <div className="py-3">
                <Field label={tr('Add your own question', 'أضف سؤالك')} value={own} onChange={setOwn} dir="auto" />
                <Button icon={Plus} className="mt-3" disabled={!own.trim()} onClick={() => { setQuestions((o) => [...o, { id: uid(), text: own.trim(), selected: true, own: true }]); setOwn('') }}>{tr('Add', 'إضافة')}</Button>
              </div>
            </Card>
          </>
        )}
        <Field label={packet ? tr('A note for the hospital or doctor (optional)', 'ملاحظة للمستشفى أو الطبيب (اختياري)') : tr('A note for the doctor (optional)', 'ملاحظة للطبيب (اختياري)')} value={note} onChange={setNote} multiline dir="auto" />
        <Button variant="primary" className="mt-6 w-full" onClick={make}>{packet ? tr('Make the packet draft', 'إعداد مسودة الملف') : tr('Make the draft', 'إعداد المسودة')}</Button>
      </Page>
    </>
  )
}

/** The original files of a packet's documents, read from this phone. */
function usePacketFiles(b: Brief | undefined, docs: Doc[]) {
  const [files, setFiles] = useState<Map<string, PacketFile[]> | null>(null)
  const ids = (b && isPacket(b) ? b.docs ?? [] : []).join(',')
  useEffect(() => {
    if (!b || !isPacket(b)) return
    let live = true
    void Promise.all((b.docs ?? []).map(async (id) => { const d = docs.find((x) => x.id === id); return [id, d ? await docFiles(d) : []] as const }))
      .then((pairs) => { if (live) setFiles(new Map(pairs)) })
    return () => { live = false }
  }, [ids]) // eslint-disable-line react-hooks/exhaustive-deps
  return files
}

// ---------------------------------------------------------------- @12 check, @13 share
export function BriefView({ id }: { id: string }) {
  const { tr, fmt, lang: uiLang } = useT()
  const W = useTr()
  const nav = useNav()
  const st = useStore()
  const b = st.briefs.find((x) => x.id === id)
  const files = usePacketFiles(b, st.docs)
  const [busy, setBusy] = useState<'' | 'link' | 'zip' | 'send'>('')
  const [err, setErr] = useState<'' | 'link' | 'big'>('')
  const [expiry, setExpiry] = useState<Expiry>(b?.expiry ?? (b && isPacket(b) ? '24h' : '7d'))
  const [confirmDel, setConfirmDel] = useState(false)
  const [sendWarn, setSendWarn] = useState(false)
  const imgUrls = useMemo(() => (files ? [...files.values()].flat().filter((f) => f.mime.startsWith('image/')).map((f) => URL.createObjectURL(f.blob)) : []), [files])
  if (!b) return <><BackHeader label={tr('Back', 'رجوع')} /><Page><p className="text-body">{tr('This share is no longer here.', 'لم تعد هذه المشاركة موجودة.')}</p></Page></>
  const packet = isPacket(b)
  const content = buildContent(st, b, files ?? undefined)
  const patch = (p: Partial<Brief>) => st.set((o) => ({ ...o, briefs: o.briefs.map((x) => (x.id === id ? { ...x, ...p } : x)) }))
  const all = files ? [...files.values()].flat() : []
  const bytes = all.reduce((a, f) => a + f.blob.size, 0)
  const pages = (content.docs ?? []).filter((d) => d.attached).reduce((a, d) => a + d.pages, 0)
  const langs: ('en' | 'ar')[] = b.lang === 'both' ? ['en', 'ar'] : [b.lang]
  const name = `${content.person.en} ${packet ? 'medical packet' : 'visit brief'} ${TODAY}`

  /** The cover (in each chosen language) and the original files, ready for a ZIP or the share menu. */
  const bundle = () => {
    const ready = { ...content, draft: false }
    const html = coverHtml(langs.map((lg) => renderToStaticMarkup(<BriefPage b={ready} lang={lg} />)).join('<hr style="margin:32px 0">'), name, langs[0])
    return [{ name: `00 Cover sheet.html`, blob: new Blob([html], { type: 'text/html' }), mime: 'text/html' }, ...all]
  }
  const share = async () => {
    setErr('')
    if (packet && bytes > LINK_LIMIT) return setErr('big')
    setBusy('link')
    const docs = packet ? await Promise.all((content.docs ?? []).map(async (d) => ({ ...d, files: await Promise.all((files?.get(d.id) ?? []).map(async (f) => ({ name: f.name, mime: f.mime, data: await toDataUrl(f.blob) }))) }))) : undefined
    const l = await makeLink({ ...content, draft: false, docs }, expiry, { profile: b.person, ids: packet ? b.docs ?? [] : [] })
    setBusy('')
    if (!l) return setErr('link')
    patch({ links: [...b.links, { ...l, revoked: false, opens: [], expiry, views: 0 }] })
  }
  const zip = async () => { setBusy('zip'); download(await makeZip(bundle()), `${name}.zip`); setBusy('') }
  const sendFiles = async () => {
    setSendWarn(false); setBusy('send')
    const fs = bundle().map((f) => new File([f.blob], f.name, { type: f.mime }))
    try { await navigator.share({ title: name, files: fs }) } catch { /* closed the share menu */ }
    setBusy('')
  }
  const canSendFiles = typeof navigator.canShare === 'function' && navigator.canShare({ files: [new File(['x'], 'x.txt', { type: 'text/plain' })] })
  return (
    <>
      <BackHeader label={W.title} />
      <Page>
        <p className="text-meta font-semibold text-mark">{packet ? W.packet : W.brief}</p>
        <h1 className="text-h1 font-semibold">{b.checked ? tr('Ready to share', 'جاهز للمشاركة') : tr('Check the draft', 'راجع المسودة')}</h1>
        <p className="mt-1 text-meta text-ink-2">{tr('Made', 'أُعدّ')} {fmt.date(b.created.slice(0, 10))}</p>
        <div className="mt-4 space-y-4 print:space-y-0" id="brief-print">
          {langs.map((lg) => <div key={lg} className="overflow-hidden rounded-card border border-line print:break-after-page print:rounded-none print:border-0"><BriefPage b={content} lang={lg} /></div>)}
          {packet && imgUrls.map((u, i) => <img key={i} src={u} alt="" className="hidden w-full print:block print:break-after-page" />)}
        </div>

        {packet && (
          <>
            <SectionHead title={tr('What is in the packet', 'ما الذي في الملف')} />
            {!files ? <Loading text={tr('Finding the original documents…', 'جارٍ البحث عن المستندات الأصلية…')} /> : (
              <>
                <p className="text-body font-semibold">{tr(`Cover sheet + ${((n) => `${n} ${n === 1 ? 'document' : 'documents'}`)(content.docs?.filter((d) => d.attached).length ?? 0)} · ${pages} ${pages === 1 ? 'page' : 'pages'} · ${sizeText(bytes, false)}`, `صفحة الغلاف + ${fmt.int(content.docs?.filter((d) => d.attached).length ?? 0)} مستندات · ${fmt.int(pages)} صفحات · ${sizeText(bytes, true)}`)}</p>
                <RowGroup className="mt-2">
                  {(content.docs ?? []).map((d) => {
                    const fs = files.get(d.id) ?? []
                    return <Row key={d.id} title={d.title[uiLang]} meta={`${fmt.date(d.date)} · ${d.source[uiLang]}`}
                      sub={d.attached ? tr(`${d.pages} ${d.pages === 1 ? 'page' : 'pages'} · ${sizeText(fs.reduce((a, f) => a + f.blob.size, 0), false)}`, `${fmt.int(d.pages)} صفحات · ${sizeText(fs.reduce((a, f) => a + f.blob.size, 0), true)}`)
                        : tr('The original is not on this phone. It is listed on the cover only.', 'الأصل غير موجود على هذا الهاتف. مذكور في صفحة الغلاف فقط.')} />
                  })}
                </RowGroup>
                {!content.docs?.length && <p className="text-body text-ink-2">{tr('No documents in this period. Go back and choose more dates or kinds.', 'لا توجد مستندات في هذه المدة. ارجع واختر تواريخ أو أنواعًا أكثر.')}</p>}
              </>
            )}
          </>
        )}

        {!b.checked ? (
          <Card className="mt-5 px-4 py-3">
            <Tick label={packet ? tr('I checked this packet', 'راجعت هذا الملف') : tr('I checked this brief', 'راجعت هذا الملخص')}
              sub={packet ? tr('The cover matches the documents, and I am happy to share every document listed.', 'صفحة الغلاف تطابق المستندات، وأوافق على مشاركة كل مستند مذكور.') : tr('Every line matches the documents, and I chose the questions.', 'كل سطر يطابق المستندات، واخترت الأسئلة بنفسي.')}
              on={false} onChange={() => patch({ checked: true, status: 'ready' })} />
          </Card>
        ) : (
          <>
            {packet ? (
              <>
                {busy === 'zip' ? <Loading text={tr('Making the file…', 'جارٍ إعداد الملف…')} /> : <Button variant="primary" icon={FileArchive} className="mt-5 w-full" disabled={!files} onClick={() => void zip()}>{tr('Download the packet (ZIP)', 'تنزيل الملف (ZIP)')}</Button>}
                <Button icon={Printer} className="mt-3 w-full" onClick={() => print()}>{tr('Print or save as PDF', 'طباعة أو حفظ كملف PDF')}</Button>
                {all.some((f) => f.mime === 'application/pdf') && <p className="mt-1 text-meta text-ink-2">{tr('The printout has the cover and the page pictures. PDF documents are in the ZIP.', 'تحتوي النسخة المطبوعة على صفحة الغلاف وصور الصفحات. مستندات PDF موجودة في ملف ZIP.')}</p>}
                {canSendFiles && <Button icon={Share2} className="mt-3 w-full" disabled={!files || busy === 'send'} onClick={() => setSendWarn(true)}>{tr('Send the files', 'إرسال الملفات')}</Button>}
                {sendWarn && (
                  <div className="mt-3"><Notice tone="warn" icon={TriangleAlert} title={tr('The files go without a code', 'تُرسل الملفات بلا رمز')}>
                    {tr('Email, WhatsApp or a hospital portal get the full files and keep a copy. Send them only to the hospital or someone you trust. A link with a code can be turned off later; sent files can’t.', 'البريد أو واتساب أو بوابة المستشفى تتلقى الملفات كاملة وتحتفظ بنسخة. أرسلها فقط للمستشفى أو لشخص تثق به. الرابط مع الرمز يمكن إيقافه لاحقًا؛ الملفات المرسلة لا يمكن استرجاعها.')}
                    <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => void sendFiles()}>{tr('Send them', 'إرسالها')}</Button><Button className="flex-1" onClick={() => setSendWarn(false)}>{tr('Cancel', 'إلغاء')}</Button></div>
                  </Notice></div>
                )}
              </>
            ) : <Button variant="primary" icon={Printer} className="mt-5 w-full" onClick={() => print()}>{tr('Print or save as PDF', 'طباعة أو حفظ كملف PDF')}</Button>}

            <SectionHead title={packet ? tr('Share by QR code and link', 'المشاركة برمز QR ورابط') : tr('Share with your doctor', 'المشاركة مع طبيبك')} />
            <Choice label={tr('The link stops working after', 'يتوقف الرابط عن العمل بعد')} value={expiry} onChange={setExpiry} options={(['24h', '7d', 'once', 'manual'] as const).map(W.expiry)} />
            {busy === 'link' ? <Loading text={packet ? tr('Locking the packet and making the link…', 'جارٍ قفل الملف وإنشاء الرابط…') : tr('Making the link…', 'جارٍ إنشاء الرابط…')} />
              : <Button icon={Link2} className="mt-4 w-full" disabled={packet && !files} onClick={() => void share()}>{packet ? tr('Make a link for the hospital or doctor', 'إنشاء رابط للمستشفى أو الطبيب') : tr('Make a link for the doctor', 'إنشاء رابط للطبيب')}</Button>}
            {err === 'link' && <div className="mt-3"><Notice tone="err" title={tr('The link couldn’t be made', 'تعذّر إنشاء الرابط')}>{tr('Check the connection and try again. You can still print it.', 'تحقق من الاتصال وأعد المحاولة. لا يزال بإمكانك طباعته.')}</Notice></div>}
            {err === 'big' && <div className="mt-3"><Notice tone="err" title={tr('This packet is too big for a link', 'هذا الملف أكبر من أن يُرسل برابط')}>{tr(`A link holds up to 20 MB and this packet is ${sizeText(bytes, false)}. Choose fewer documents, or download it.`, `يتسع الرابط لـ 20 م.ب وهذا الملف ${sizeText(bytes, true)}. اختر مستندات أقل، أو نزّله.`)}</Notice></div>}
            {b.links.slice().reverse().map((l) => <LinkCard key={l.id} l={l} packet={packet} onChange={(x) => patch({ links: b.links.map((y) => (y.id === l.id ? { ...y, ...x } : y)) })} />)}
          </>
        )}
        <div className="mt-6 border-t border-line pt-4">
          {!confirmDel ? <Button variant="quiet" icon={Trash2} onClick={() => setConfirmDel(true)}>{packet ? tr('Delete this packet', 'حذف هذا الملف') : tr('Delete this summary', 'حذف هذا الملخص')}</Button> : (
            <Notice tone="err" title={tr('Delete it? Its links stop working.', 'حذفه؟ ستتوقف روابطه عن العمل.')}><div className="mt-2 flex gap-2"><Button className="flex-1" onClick={() => { b.links.forEach((l) => void revokeLink(l.id, l.owner)); st.set((o) => ({ ...o, briefs: o.briefs.filter((x) => x.id !== id) })); nav.back() }}>{tr('Delete', 'حذف')}</Button><Button className="flex-1" onClick={() => setConfirmDel(false)}>{tr('Cancel', 'إلغاء')}</Button></div></Notice>
          )}
        </div>
      </Page>
    </>
  )
}

function LinkCard({ l, packet, onChange }: { l: BriefLink; packet: boolean; onChange: (x: Partial<BriefLink>) => void }) {
  const { tr, fmt, lang } = useT()
  const nav = useNav()
  const [qr, setQr] = useState('')
  const [warn, setWarn] = useState(false)
  const [checking, setChecking] = useState(false)
  const expiry: Expiry = l.expiry ?? '7d'
  const expired = new Date(l.expiresAt) < new Date()
  const dead = l.revoked || expired || l.usedUp
  const time = (iso: string) => new Intl.DateTimeFormat(lang === 'ar' ? 'ar-u-nu-latn' : 'en-GB', { hour: '2-digit', minute: '2-digit' }).format(new Date(iso))
  const day = (iso: string) => fmt.date(new Date(new Date(iso).getTime() - new Date().getTimezoneOffset() * 60_000).toISOString().slice(0, 10))
  useEffect(() => { void QRCode.toDataURL(l.url, { margin: 1, width: 480, color: { dark: '#123C46', light: '#FFFFFF' } }).then(setQr) }, [l.url])
  const refresh = async () => { setChecking(true); const s = await linkStatus(l.id, l.owner); setChecking(false); if (s) onChange({ opens: s.opens, revoked: s.revoked, expiresAt: s.expiresAt, views: s.views, usedUp: s.usedUp }) }
  useEffect(() => { void refresh() }, []) // eslint-disable-line react-hooks/exhaustive-deps
  const sendIt = async () => {
    setWarn(false)
    const text = packet ? tr('My medical packet from Medora. You will need the code I give you separately.', 'ملفي الطبي من ميدورا. ستحتاج إلى الرمز الذي سأعطيك إياه بشكل منفصل.') : tr('My visit summary from Medora. You will need the code I give you separately.', 'ملخص زيارتي من ميدورا. ستحتاج إلى الرمز الذي سأعطيك إياه بشكل منفصل.')
    if (navigator.share) await navigator.share({ title: packet ? tr('Medical packet', 'ملف طبي') : tr('Visit summary', 'ملخص الزيارة'), text, url: l.url }).catch(() => undefined)
    else { await navigator.clipboard?.writeText(l.url); nav.showToast(tr('Link copied', 'نُسخ الرابط')) }
  }
  const state = l.revoked ? tr('Turned off', 'متوقف') : l.usedUp ? tr('Opened once. It no longer works.', 'فُتح مرة واحدة. لم يعد يعمل.') : expired ? tr('Expired', 'منتهي الصلاحية')
    : expiry === 'once' ? tr(`One opening only · until ${day(l.expiresAt)}`, `فتح مرة واحدة فقط · حتى ${day(l.expiresAt)}`)
    : expiry === 'manual' ? tr(`Works until you turn it off (at most until ${day(l.expiresAt)})`, `يعمل حتى توقفه (حتى ${day(l.expiresAt)} كحد أقصى)`)
    : tr(`Works until ${day(l.expiresAt)}, ${time(l.expiresAt)}`, `يعمل حتى ${day(l.expiresAt)}، ${time(l.expiresAt)}`)
  const views = l.views ?? l.opens.length
  return (
    <Card className="mt-4 px-4 py-4">
      <p className={cx('inline-flex rounded-full px-3 py-1 text-meta font-semibold', dead ? 'bg-tint text-ink-2' : 'bg-warn-bg text-warn')}>{state}</p>
      {!dead && (
        <>
          {qr && <img src={qr} alt={tr('QR code for the link. Scan it with a phone camera.', 'رمز QR للرابط. امسحه بكاميرا الهاتف.')} className="mx-auto mt-3 size-56" />}
          <p className="mt-3 text-body">{tr('Access code', 'رمز الدخول')}: <bdi dir="ltr" className="num text-lead font-semibold tracking-[0.2em]">{l.code}</bdi></p>
          <p className="text-meta text-ink-2">{tr('Say this code, or send it in a separate message. The link does not work without it.', 'قل هذا الرمز، أو أرسله في رسالة منفصلة. لا يعمل الرابط بدونه.')}</p>
          <div className="mt-3 flex flex-col gap-2">
            <Button icon={Share2} className="flex-1" onClick={() => setWarn(true)}>{tr('Send the link', 'إرسال الرابط')}</Button>
            <Button icon={Copy} className="flex-1" onClick={() => { void navigator.clipboard?.writeText(l.url); nav.showToast(tr('Link copied', 'نُسخ الرابط')) }}>{tr('Copy the link', 'نسخ الرابط')}</Button>
          </div>
          <p className="mt-3 text-meta text-ink-2">{tr('You can turn this link off at any time. The QR code stops working too.', 'يمكنك إيقاف هذا الرابط في أي وقت. ويتوقف رمز QR أيضًا.')}</p>
          {warn && (
            <div className="mt-3"><Notice tone="warn" icon={TriangleAlert} title={tr('Before you send it', 'قبل الإرسال')}>
              {tr('Apps like WhatsApp keep a copy of the message. Send the code another way, so the link alone can’t open it.', 'تطبيقات مثل واتساب تحتفظ بنسخة من الرسالة. أرسل الرمز بطريقة أخرى، حتى لا يفتحه الرابط وحده.')}
              <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => void sendIt()}>{tr('Send it', 'إرساله')}</Button><Button className="flex-1" onClick={() => setWarn(false)}>{tr('Cancel', 'إلغاء')}</Button></div>
            </Notice></div>
          )}
        </>
      )}
      <SectionHead title={views ? tr(`Opened ${views} ${views === 1 ? 'time' : 'times'}`, `فُتح ${fmt.int(views)} مرات`) : tr('Opened', 'مرات الفتح')} />
      {checking ? <Loading text={tr('Checking…', 'جارٍ التحقق…')} /> : l.opens.length ? <ul className="space-y-1">{l.opens.map((o, i) => <li key={i} className="text-body">{day(o.at)}, <bdi dir="ltr">{time(o.at)}</bdi> · {o.device}</li>)}</ul> : <p className="text-body text-ink-2">{tr('Not opened yet.', 'لم يُفتح بعد.')}</p>}
      {!checking && <Button variant="quiet" className="mt-1" onClick={() => void refresh()}>{tr('Check again', 'تحقق مرة أخرى')}</Button>}
      {!dead && <Button variant="quiet" className="mt-3" onClick={() => void revokeLink(l.id, l.owner).then((ok) => { if (ok) onChange({ revoked: true }) })}>{tr('Turn off this link', 'إيقاف هذا الرابط')}</Button>}
    </Card>
  )
}

export function Briefs() {
  const { tr, fmt, lx } = useT()
  const W = useTr()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const list = st.briefs.filter((b) => b.person === p.id).slice().reverse()
  return (
    <>
      <BackHeader label={tr('Back', 'رجوع')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Your shares', 'ما شاركته')}</h1>
        {list.length ? <RowGroup className="mt-4">{list.map((b) => {
          const a = st.appts.find((x) => x.id === b.appt)
          const live = b.links.filter((l) => !l.revoked && !l.usedUp && new Date(l.expiresAt) > new Date()).length
          return <Row key={b.id} title={isPacket(b) ? W.packet : a ? `${W.brief} · ${lx(a.doctor)}` : W.brief} meta={fmt.date(b.created.slice(0, 10))}
            sub={b.checked ? tr(`${live} working links`, `${fmt.int(live)} روابط تعمل`) : tr('Draft', 'مسودة')} onClick={() => nav.go({ name: 'brief', id: b.id })} />
        })}</RowGroup>
          : <p className="mt-4 text-body text-ink-2">{tr('Nothing shared yet.', 'لم تشارك شيئًا بعد.')}</p>}
        <Button variant="primary" icon={Plus} className="mt-5 w-full" onClick={() => nav.go({ name: "brief-new" })}>{W.title}</Button>
      </Page>
    </>
  )
}
