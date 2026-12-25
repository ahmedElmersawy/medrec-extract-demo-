// Stage 4 (records): a document with its real page and, labelled apart, what Medora read from it; medicines;
// allergies and conditions; appointments; and the record summary, where every line names its source.
import { Bell, CalendarDays, Check, ClipboardList, FileText, Mic, Pencil, Plus, Trash2, TriangleAlert, UserRound } from 'lucide-react'
import { useEffect, useState } from 'react'
import { BackHeader, Page } from '../chrome'
import { supplyEnds, TODAY } from '../data'
import { useT } from '../i18n'
import { getPages, dropPages } from '../lib/pagestore'
import { useNav } from '../nav'
import { SAMPLE_VALUES, uid, useStore, type Appt, type Med, type ReadValue } from '../store'
import { Button, Card, Choice, Field, Notice, Row, RowGroup, SectionHead, StatusTag, Switch, usePerson } from '../ui'

const RESULT_BOX: Record<string, string> = { glucose: 'v-g', hba1c: 'v-a', ldl: 'v-l', egfr: 'v-e' }

// ---------------------------------------------------------------- document
export function DocDetail({ id, from }: { id: string; from?: string }) {
  const { t, tr, l, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const d = st.docs.find((x) => x.id === id)
  const [imgs, setImgs] = useState<string[]>(d?.sampleImage ? [d.sampleImage] : [])
  const [focus, setFocus] = useState<string | null>(from ? RESULT_BOX[from] ?? null : null)
  const [edit, setEdit] = useState<string | null>(null)
  const [val, setVal] = useState('')
  const [mode, setMode] = useState<'view' | 'move' | 'delete'>('view')
  const [moveTo, setMoveTo] = useState('')
  useEffect(() => { if (d?.pagesKey && !d.sampleImage) void getPages(d.pagesKey).then((p) => { if (p?.kind === 'images') setImgs(p.blobs.map((b) => URL.createObjectURL(b))) }) }, [d?.pagesKey, d?.sampleImage])
  if (!d) return <><BackHeader label={t.back} /><Page><p className="text-body">{tr('This document is no longer in the record.', 'لم يعد هذا المستند في السجل.')}</p></Page></>
  const values: ReadValue[] = d.values ?? (d.id === 'd01' ? SAMPLE_VALUES : [])
  const results = st.results(d.person).filter((r) => r.doc === d.id || r.history.some((h) => h.doc === d.id))
  const owner = st.people.find((p) => p.id === d.person)
  const critical = values.some((v) => /crit|panic|حرج/i.test(v.flag ?? '')) || results.some((r) => r.critical && r.doc === d.id)
  const box = values.find((v) => v.id === focus)?.box
  const resultOf = (v: ReadValue) => (v.kind !== 'lab' ? undefined : results.find((r) => r.id === `${d.id}:${v.id}` || (d.id === 'd01' && RESULT_BOX[r.id] === v.id)))
  const fix = (vid: string) => st.set((o) => ({ ...o, docs: o.docs.map((x) => (x.id === id ? { ...x, values: values.map((v) => (v.id === vid ? { ...v, value: val.trim(), original: v.original ?? v.value, status: 'fixed' } : v)) } : x)) }))
  const del = () => {
    const before = st.docs
    st.set((o) => ({ ...o, docs: o.docs.filter((x) => x.id !== id) }))
    nav.back()
    nav.showToast(tr('Document deleted', 'حُذف المستند'), () => st.set((o) => ({ ...o, docs: before })))
    setTimeout(() => { if (d.pagesKey) void dropPages(d.pagesKey) }, 7000)
  }
  const move = () => {
    const to = st.people.find((p) => p.id === moveTo); if (!to) return
    st.set((o) => ({ ...o, docs: o.docs.map((x) => (x.id === id ? { ...x, person: to.id } : x)), meds: o.meds.map((m) => (m.doc === id ? { ...m, person: to.id } : m)), allergies: o.allergies.map((a) => (a.doc === id ? { ...a, person: to.id } : a)), conditions: o.conditions.map((c) => (c.doc === id ? { ...c, person: to.id } : c)) }))
    nav.back(); nav.showToast(tr(`Moved to ${l(to.short)}'s record`, `نُقل إلى سجل ${l(to.short)}`))
  }
  return (
    <>
      <BackHeader label={t.back} />
      <Page>
        {critical && <div className="mb-4"><Notice tone="err" icon={TriangleAlert} title={t.critical}>{tr('The lab marked a result on this report critical. Call your doctor or the lab today.', 'علّم المختبر نتيجة في هذا التقرير بأنها حرجة. اتصل بطبيبك أو بالمختبر اليوم.')}</Notice></div>}
        <h1 className="text-h1 font-semibold">{l(d.title)}</h1>
        <p className="mt-1 text-meta text-ink-2">{l(d.source)} · {fmt.date(d.date)} · {tr(`${d.pages} ${d.pages === 1 ? 'page' : 'pages'}`, `${fmt.int(d.pages)} صفحات`)}</p>
        {owner && owner.relation !== 'self' && <p className="text-meta text-ink-2">{tr(`In ${l(owner.short)}'s record`, `في سجل ${l(owner.short)}`)}</p>}

        <SectionHead title={tr('The document', 'المستند')} />
        {imgs.length ? imgs.map((src, i) => (
          <div key={src} className="relative mb-3 overflow-hidden rounded-card border border-line bg-card">
            <img src={src} alt={tr(`Page ${i + 1} of the document`, `الصفحة ${i + 1} من المستند`)} className="block w-full" />
            {i === 0 && box && <span aria-hidden className="absolute rounded border-[3px] border-mark bg-chart/20" style={{ left: `${box[0]}%`, top: `${box[1]}%`, width: `${box[2]}%`, height: `${box[3]}%` }} />}
          </div>
        )) : <Card className="px-4 py-4"><p className="text-body">{d.origin === 'sample' ? tr('This sample document has no picture of the page. The printed lines are below.', 'لا توجد صورة للصفحة في هذا المستند التجريبي. الأسطر المطبوعة أدناه.') : tr('The page picture is not on this phone.', 'صورة الصفحة غير موجودة على هذا الهاتف.')}</p>
          {results.filter((r) => r.doc === d.id && !values.length).map((r) => <p key={r.id} dir="ltr" className="num mt-2 font-mono text-meta">{r.line}</p>)}
          {results.filter((r) => r.doc !== d.id).flatMap((r) => r.history.filter((h) => h.doc === d.id).map((h) => (
            <button key={r.id + h.date} type="button" onClick={() => nav.go({ name: 'lab', id: r.id })} className="mt-2 flex min-h-12 w-full items-center justify-between gap-3 text-start">
              <span className="text-body font-semibold">{l(r.name)}</span><bdi dir="ltr" className="num text-body font-semibold">{fmt.num(h.value, r.dp)} {r.unit}</bdi>
            </button>
          )))}
        </Card>}

        {values.length > 0 && (
          <section aria-labelledby="read" className="mt-6 rounded-card border-2 border-dashed border-field px-4 py-4">
            <h2 id="read" className="text-h2 font-semibold">{tr('What Medora read', 'ما قرأه ميدورا')}</h2>
            <p className="text-meta text-ink-2">{imgs.length ? tr('Read by AI from the page above and checked by you. If anything differs, the page is right.', 'قرأه الذكاء الاصطناعي من الصفحة أعلاه وراجعته أنت. إن اختلف شيء فالصفحة هي الصحيحة.') : tr('Read by AI from the document and checked by you. If anything differs, the paper is right.', 'قرأه الذكاء الاصطناعي من المستند وراجعته أنت. إن اختلف شيء فالورقة هي الصحيحة.')}</p>
            <ul className="mt-3 divide-y divide-line">
              {values.filter((v) => v.status !== 'removed').map((v) => (
                <li key={v.id} className="py-3">
                  <button type="button" onClick={() => setFocus(v.id)} className="block min-h-12 w-full text-start">
                    <bdi dir="ltr" className="block text-lead font-semibold">{v.label}{v.value && `: ${v.value}${v.unit ? ' ' + v.unit : ''}`}</bdi>
                    {v.range && <span className="block text-meta text-ink-2">{t.labRange}: <bdi dir="ltr">{v.range}</bdi></span>}
                    {v.flag && <span className="block text-meta font-semibold">{t.printedFlag(v.flag)}</span>}
                    {v.original && <span className="block text-meta text-ink-2">{tr('You corrected it. Medora read', 'صحّحته. قرأ ميدورا')}: <bdi dir="ltr">{v.original}</bdi></span>}
                    <span className="block text-meta text-ink-2">{tr(`Page ${v.page}`, `الصفحة ${fmt.int(v.page)}`)}</span>
                  {v.box && <span className="sr-only">{tr(' · show on the page', ' · إظهار في الصفحة')}</span>}</button>
                  {resultOf(v) && <div className="flex flex-wrap items-center gap-x-3"><StatusTag r={resultOf(v)!} /><button type="button" onClick={() => nav.go({ name: 'lab', id: resultOf(v)!.id })} className="min-h-12 text-meta font-semibold underline underline-offset-4">{tr('See this result', 'عرض هذه النتيجة')}</button></div>}
                  {edit === v.id ? (
                    <div><Field label={tr('The value printed on the page', 'القيمة المطبوعة في الصفحة')} value={val} onChange={setVal} dir="ltr" />
                      <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => { fix(v.id); setEdit(null); nav.showToast(tr('Value corrected', 'صُحّحت القيمة')) }}>{tr('Save the fix', 'حفظ التصحيح')}</Button><Button className="flex-1" onClick={() => setEdit(null)}>{tr('Cancel', 'إلغاء')}</Button></div></div>
                  ) : d.origin !== 'sample' && <Button variant="quiet" icon={Pencil} onClick={() => { setEdit(v.id); setVal(v.value) }}>{tr('Correct this value', 'تصحيح هذه القيمة')}</Button>}
                </li>
              ))}
            </ul>

          </section>
        )}

        <SectionHead title={tr('Manage', 'إدارة')} />
        {mode === 'view' && (
          <RowGroup>
            {st.people.length > 1 && <Row icon={UserRound} title={tr('Move to another person', 'نقل إلى شخص آخر')} onClick={() => setMode('move')} />}
            <Row icon={Trash2} title={tr('Delete this document', 'حذف هذا المستند')} onClick={() => setMode('delete')} />
          </RowGroup>
        )}
        {mode === 'move' && (
          <Card className="px-4 py-4">
            <Choice label={tr('Whose document is it?', 'لمن هذا المستند؟')} value={moveTo} onChange={setMoveTo} options={st.people.filter((p) => p.id !== d.person).map((p) => [p.id, l(p.name)])} />
            <div className="mt-4 flex gap-2"><Button className="flex-1" disabled={!moveTo} onClick={move}>{tr('Move it', 'نقله')}</Button><Button className="flex-1" onClick={() => setMode('view')}>{tr('Cancel', 'إلغاء')}</Button></div>
          </Card>
        )}
        {mode === 'delete' && (
          <Notice tone="err" title={tr('Delete this document?', 'حذف هذا المستند؟')}>
            {tr('Its results leave the record too. You can undo for a few seconds.', 'ستُزال نتائجه من السجل أيضًا. يمكنك التراجع خلال ثوانٍ.')}
            <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={del}>{tr('Delete', 'حذف')}</Button><Button className="flex-1" onClick={() => setMode('view')}>{tr('Cancel', 'إلغاء')}</Button></div>
          </Notice>
        )}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- medicine
export function MedDetail({ id }: { id: string }) {
  const { t, tr, l, fmt, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const m = st.meds.find((x) => x.id === id)
  const [stopping, setStopping] = useState(false)
  if (!m) return <><BackHeader label={t.segMeds} /><Page><p className="text-body">{tr('This medicine is no longer in the record.', 'لم يعد هذا الدواء في السجل.')}</p></Page></>
  const doc = st.docs.find((d) => d.id === m.doc)
  const stop = () => {
    st.set((o) => ({ ...o, meds: o.meds.map((x) => (x.id === id ? { ...x, stopped: { at: TODAY }, history: [...x.history, { at: TODAY, what: { en: 'Marked as stopped by you', ar: 'وضعتَ علامة إيقاف' } }] } : x)) }))
    setStopping(false); nav.showToast(tr('Marked as stopped', 'وُضعت علامة إيقاف'), () => st.set((o) => ({ ...o, meds: o.meds.map((x) => (x.id === id ? m : x)) })))
  }
  return (
    <>
      <BackHeader label={t.segMeds} />
      <Page>
        <h1 className="text-h1 font-semibold"><bdi dir="ltr">{m.name}</bdi></h1>
        <p className="mt-2 text-lead">{lx(m.dose)}</p>
        {m.printed && <p className="mt-1 text-meta text-ink-2">{t.printedOnRx(m.printed)}</p>}
        {m.stopped && <div className="mt-4"><Notice title={tr(`Stopped on ${fmt.date(m.stopped.at)}`, `أُوقف في ${fmt.date(m.stopped.at)}`)} /></div>}
        <SectionHead title={tr('Where this comes from', 'مصدر هذه المعلومات')} />
        <RowGroup>
          {doc ? <Row icon={FileText} title={l(doc.title)} meta={`${l(doc.source)} · ${fmt.date(doc.date)}`} onClick={() => nav.go({ name: 'doc', id: doc.id })} /> : <Row title={m.by === 'self' ? tr('Added by you', 'أضفته بنفسك') : tr('No document', 'لا يوجد مستند')} />}
          {m.prescriber && <Row title={tr('Prescribed by', 'وصفه')} meta={l(m.prescriber)} />}
          {m.supply && <Row title={tr('Supply', 'الكمية')} meta={t.supply(fmt.date(supplyEnds(m.supply)), fmt.int(m.supply.days), fmt.date(m.supply.start))} />}
        </RowGroup>
        <SectionHead title={tr('History', 'السجل')} />
        <ul className="space-y-2">{m.history.map((h, i) => <li key={i} className="text-body"><span className="text-meta text-ink-2">{fmt.date(h.at)}</span> · {l(h.what)}</li>)}</ul>
        <div className="mt-6 space-y-3">
          <Button icon={Pencil} className="w-full" onClick={() => nav.go({ name: 'med-edit', id })}>{tr('Edit', 'تعديل')}</Button>
          {!m.stopped && !stopping && <Button className="w-full" onClick={() => setStopping(true)}>{tr('Mark as stopped', 'وضع علامة إيقاف')}</Button>}
          {stopping && (
            <Notice tone="warn" icon={TriangleAlert} title={tr('Only record this if your doctor told you to stop.', 'سجّل هذا فقط إذا طلب منك طبيبك التوقف.')}>
              {tr('Medora does not advise on starting, stopping or changing a medicine.', 'لا ينصح ميدورا ببدء دواء أو إيقافه أو تغييره.')}
              <div className="mt-3 flex flex-col gap-2"><Button className="flex-1" onClick={stop}>{tr('My doctor told me to stop', 'طلب طبيبي التوقف')}</Button><Button className="flex-1" onClick={() => setStopping(false)}>{tr('Cancel', 'إلغاء')}</Button></div>
            </Notice>
          )}
        </div>
      </Page>
    </>
  )
}

export function MedEdit({ id }: { id?: string }) {
  const { tr, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const m = id ? st.meds.find((x) => x.id === id) : undefined
  const [name, setName] = useState(m?.name ?? '')
  const [dose, setDose] = useState(m ? lx(m.dose) : '')
  const save = () => {
    if (m) st.set((o) => ({ ...o, meds: o.meds.map((x) => (x.id === m.id ? { ...x, name: name.trim(), dose: dose.trim(), history: [...x.history, { at: TODAY, what: { en: 'Edited by you', ar: 'عدّلته أنت' } }] } : x)) }))
    else st.set((o) => ({ ...o, meds: [...o.meds, { id: uid(), person: p.id, name: name.trim(), dose: dose.trim(), by: 'self', history: [{ at: TODAY, what: { en: 'Added by you', ar: 'أضفته أنت' } }] } satisfies Med] }))
    nav.back(); nav.showToast(m ? tr('Medicine updated', 'حُدّث الدواء') : tr('Medicine added', 'أُضيف الدواء'))
  }
  return (
    <>
      <BackHeader label={m ? tr('Edit medicine', 'تعديل الدواء') : tr('Add a medicine', 'إضافة دواء')} />
      <Page>
        <h1 className="text-h1 font-semibold">{m ? tr('Edit medicine', 'تعديل الدواء') : tr('Add a medicine by hand', 'إضافة دواء يدويًا')}</h1>
        <p className="mt-1 text-body text-ink-2">{tr('Write it as it is on the box or the prescription. It shows as “Added by you”.', 'اكتبه كما هو على العلبة أو الوصفة. سيظهر بعبارة «أضفته بنفسك».')}</p>
        <Field label={tr('Medicine name', 'اسم الدواء')} value={name} onChange={setName} dir="auto" />
        <Field label={tr('How much and when', 'الكمية والوقت')} hint={tr('For example: 500 mg, twice a day with meals', 'مثال: 500 mg، مرتين يوميًا مع الوجبات')} value={dose} onChange={setDose} />
        <Button variant="primary" className="mt-6 w-full" disabled={!name.trim()} onClick={save}>{tr('Save', 'حفظ')}</Button>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- allergies and conditions
export function Allergies() {
  const { t, tr, l, lx, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, short } = usePerson()
  const [adding, setAdding] = useState<null | 'allergy' | 'condition'>(null)
  const [name, setName] = useState('')
  const [reaction, setReaction] = useState('')
  const al = st.allergies.filter((a) => a.person === p.id)
  const co = st.conditions.filter((c) => c.person === p.id)
  const src = (doc?: string, by?: string) => { const d = st.docs.find((x) => x.id === doc); return d ? `${l(d.title)} · ${fmt.date(d.date)}` : by === 'self' ? tr('Added by you', 'أضفته بنفسك') : '' }
  const add = () => {
    if (adding === 'allergy') st.set((o) => ({ ...o, allergies: [...o.allergies, { id: uid(), person: p.id, name: name.trim(), reaction: reaction.trim(), by: 'self' }] }))
    else st.set((o) => ({ ...o, conditions: [...o.conditions, { id: uid(), person: p.id, name: name.trim(), by: 'self' }] }))
    setAdding(null); setName(''); setReaction('')
  }
  return (
    <>
      <BackHeader label={t.back} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Allergies and conditions', 'الحساسية والحالات الصحية')}</h1>
        <SectionHead title={t.allergies} />
        {al.length ? <RowGroup>{al.map((a) => <Row key={a.id} title={t.allergyLine(lx(a.name), lx(a.reaction))} meta={src(a.doc, a.by)} onClick={a.doc ? () => nav.go({ name: 'doc', id: a.doc! }) : undefined} />)}</RowGroup>
          : <p className="text-body text-ink-2">{tr(`No allergies in ${short}'s record.`, `لا توجد حساسية في سجل ${short}.`)}</p>}
        <SectionHead title={tr('Conditions', 'الحالات الصحية')} />
        {co.length ? <RowGroup>{co.map((c) => <Row key={c.id} title={lx(c.name)} meta={src(c.doc, c.by)} onClick={c.doc ? () => nav.go({ name: 'doc', id: c.doc! }) : undefined} />)}</RowGroup>
          : <p className="text-body text-ink-2">{tr(`No conditions in ${short}'s record.`, `لا توجد حالات صحية في سجل ${short}.`)}</p>}
        {!adding ? (
          <div className="mt-5 space-y-3">
            <Button icon={Plus} className="w-full" onClick={() => setAdding('allergy')}>{tr('Add an allergy', 'إضافة حساسية')}</Button>
            <Button icon={Plus} className="w-full" onClick={() => setAdding('condition')}>{tr('Add a condition', 'إضافة حالة صحية')}</Button>
          </div>
        ) : (
          <Card className="mt-5 px-4 py-4">
            <Field label={adding === 'allergy' ? tr('Allergic to', 'الحساسية من') : tr('Condition', 'الحالة الصحية')} value={name} onChange={setName} dir="auto" />
            {adding === 'allergy' && <Field label={tr('What happens (optional)', 'ماذا يحدث (اختياري)')} value={reaction} onChange={setReaction} />}
            <div className="mt-4 flex gap-2"><Button className="flex-1" disabled={!name.trim()} onClick={add}>{tr('Save', 'حفظ')}</Button><Button className="flex-1" onClick={() => setAdding(null)}>{tr('Cancel', 'إلغاء')}</Button></div>
          </Card>
        )}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- appointments
export function Appts({ id }: { id?: string }) {
  const { t, tr, fmt, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const [del, setDel] = useState(false)
  const a = id ? st.appts.find((x) => x.id === id) : undefined
  if (id && a) {
    return (
      <>
        <BackHeader label={tr('Appointments', 'المواعيد')} />
        <Page>
          <p className="text-meta text-ink-2">{fmt.weekday(a.date)}{a.time && <> · <bdi dir="ltr">{a.time}</bdi></>}</p>
          <h1 className="text-h1 font-semibold">{lx(a.doctor)}</h1>
          {a.place && <p className="text-body text-ink-2">{a.place}</p>}
          <Card className="mt-4"><Switch label={tr('Remind me the day before', 'ذكّرني قبلها بيوم')} on={a.reminder} onChange={(v) => st.set((o) => ({ ...o, appts: o.appts.map((x) => (x.id === a.id ? { ...x, reminder: v } : x)) }))} /></Card>
          <Button variant="primary" icon={ClipboardList} className="mt-5 w-full" onClick={() => nav.go({ name: 'brief-new', id: a.id })}>{t.prepareSummary}</Button>
          <Button icon={Mic} className="mt-3 w-full" onClick={() => nav.setTab('visits', { name: 'consent' })}>{tr('Record this visit', 'تسجيل هذه الزيارة')}</Button>
          <Button icon={Pencil} className="mt-3 w-full" onClick={() => nav.go({ name: 'appt-edit', id: a.id })}>{tr('Edit', 'تعديل')}</Button>
          {!del ? <Button variant="quiet" icon={Trash2} className="mt-3" onClick={() => setDel(true)}>{tr('Delete this appointment', 'حذف هذا الموعد')}</Button> : (
            <div className="mt-3"><Notice tone="err" title={tr('Delete this appointment?', 'حذف هذا الموعد؟')}><div className="mt-2 flex gap-2"><Button className="flex-1" onClick={() => { st.set((o) => ({ ...o, appts: o.appts.filter((x) => x.id !== a.id) })); nav.back() }}>{tr('Delete', 'حذف')}</Button><Button className="flex-1" onClick={() => setDel(false)}>{tr('Cancel', 'إلغاء')}</Button></div></Notice></div>
          )}
        </Page>
      </>
    )
  }
  const list = st.appts.filter((x) => x.person === p.id).sort((x, y) => x.date.localeCompare(y.date))
  return (
    <>
      <BackHeader label={t.back} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Appointments', 'المواعيد')}</h1>
        {list.length ? <RowGroup className="mt-4">{list.map((x) => <Row key={x.id} icon={CalendarDays} title={lx(x.doctor)} meta={`${fmt.weekday(x.date)}${x.time ? ' · ' + x.time : ''}`} sub={x.reminder ? <span className="inline-flex items-center gap-1"><Bell aria-hidden size={14} />{tr('Reminder on', 'التذكير مفعّل')}</span> : undefined} onClick={() => nav.go({ name: 'appts', id: x.id })} />)}</RowGroup>
          : <p className="mt-4 text-body text-ink-2">{tr('No appointments yet.', 'لا توجد مواعيد بعد.')}</p>}
        <Button variant="primary" icon={Plus} className="mt-5 w-full" onClick={() => nav.go({ name: 'appt-edit' })}>{tr('Add an appointment', 'إضافة موعد')}</Button>
      </Page>
    </>
  )
}

export function ApptEdit({ id }: { id?: string }) {
  const { tr, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const a = id ? st.appts.find((x) => x.id === id) : undefined
  const [doctor, setDoctor] = useState(a ? lx(a.doctor) : '')
  const [place, setPlace] = useState(a?.place ?? '')
  const [date, setDate] = useState(a?.date ?? '')
  const [time, setTime] = useState(a?.time ?? '')
  const [reminder, setReminder] = useState(a?.reminder ?? true)
  const past = date && date < TODAY
  const save = () => {
    const x: Appt = { id: a?.id ?? uid(), person: a?.person ?? p.id, doctor: doctor.trim(), place: place.trim() || undefined, date, time: time || undefined, reminder }
    st.set((o) => ({ ...o, appts: a ? o.appts.map((y) => (y.id === a.id ? x : y)) : [...o.appts, x] }))
    nav.back(); nav.showToast(a ? tr('Appointment updated', 'حُدّث الموعد') : tr('Appointment added', 'أُضيف الموعد'))
  }
  return (
    <>
      <BackHeader label={a ? tr('Edit appointment', 'تعديل الموعد') : tr('Add an appointment', 'إضافة موعد')} />
      <Page>
        <h1 className="text-h1 font-semibold">{a ? tr('Edit appointment', 'تعديل الموعد') : tr('Add an appointment', 'إضافة موعد')}</h1>
        <Field label={tr('Doctor or clinic', 'الطبيب أو العيادة')} value={doctor} onChange={setDoctor} dir="auto" />
        <Field label={tr('Place (optional)', 'المكان (اختياري)')} value={place} onChange={setPlace} dir="auto" />
        <Field label={tr('Date', 'التاريخ')} type="date" value={date} onChange={setDate} dir="ltr" error={past ? tr('This date has passed.', 'هذا التاريخ قد مضى.') : undefined} />
        <Field label={tr('Time (optional)', 'الوقت (اختياري)')} type="time" value={time} onChange={setTime} dir="ltr" />
        <Card className="mt-4"><Switch label={tr('Remind me the day before', 'ذكّرني قبلها بيوم')} on={reminder} onChange={setReminder} /></Card>
        <Button variant="primary" className="mt-6 w-full" disabled={!doctor.trim() || !date || Boolean(past)} onClick={save}>{tr('Save', 'حفظ')}</Button>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- record summary (made by code; every line has a source)
export function Summary() {
  const { t, tr, l, lx, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, short } = usePerson()
  const docT = (id?: string) => { const d = st.docs.find((x) => x.id === id); return d ? `${l(d.title)} · ${fmt.date(d.date)}` : undefined }
  const results = st.results(p.id)
  const meds = st.meds.filter((m) => m.person === p.id && !m.stopped)
  const al = st.allergies.filter((a) => a.person === p.id), co = st.conditions.filter((c) => c.person === p.id)
  const Src = ({ doc, by }: { doc?: string; by?: string }) => doc ? <button type="button" onClick={() => nav.go({ name: 'doc', id: doc })} className="mt-0.5 inline-flex min-h-12 items-center text-start text-meta font-semibold underline underline-offset-4">{tr('Source', 'المصدر')}: {docT(doc)}</button> : <span className="block text-meta text-ink-2">{by === 'self' ? tr('Source: added by you', 'المصدر: أضفته بنفسك') : ''}</span>
  const empty = !results.length && !meds.length && !al.length && !co.length
  return (
    <>
      <BackHeader label={t.back} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr(`${short}'s record summary`, `ملخص سجل ${short}`)}</h1>
        <p className="mt-1 text-body text-ink-2">{tr('Copied from the documents in the record, with each line’s source. Nothing here is a judgement.', 'منسوخ من المستندات في السجل، مع مصدر كل سطر. لا شيء هنا حكم طبي.')}</p>
        {empty && <Card className="mt-4 px-5 py-5"><p className="text-body">{tr('Nothing to summarise yet. Add a document first.', 'لا يوجد ما يُلخَّص بعد. أضف مستندًا أولًا.')}</p><Button variant="primary" className="mt-4 w-full" onClick={() => nav.openSheet('add')}>{t.addDoc}</Button></Card>}
        {(al.length > 0 || co.length > 0) && <><SectionHead title={tr('Allergies and conditions', 'الحساسية والحالات الصحية')} />
          <Card className="divide-y divide-line px-4">{al.map((a) => <div key={a.id} className="py-3"><p className="text-body font-semibold">{t.allergyLine(lx(a.name), lx(a.reaction))}</p><Src doc={a.doc} by={a.by} /></div>)}{co.map((c) => <div key={c.id} className="py-3"><p className="text-body font-semibold">{lx(c.name)}</p><Src doc={c.doc} by={c.by} /></div>)}</Card></>}
        {meds.length > 0 && <><SectionHead title={t.segMeds} />
          <Card className="divide-y divide-line px-4">{meds.map((m) => <div key={m.id} className="py-3"><p className="text-body font-semibold"><bdi dir="ltr">{m.name}</bdi>: {lx(m.dose)}</p><Src doc={m.doc} by={m.by} /></div>)}</Card></>}
        {results.length > 0 && <><SectionHead title={t.latestResults} />
          <Card className="divide-y divide-line px-4">{results.map((r) => <div key={r.id} className="py-3"><p className="text-body font-semibold">{l(r.name)}: <bdi dir="ltr">{fmt.num(r.value, r.dp)} {r.unit}</bdi></p><StatusTag r={r} /><Src doc={r.doc} /></div>)}</Card></>}
        {!empty && <Button variant="primary" icon={Check} className="mt-6 w-full" onClick={() => nav.go({ name: 'brief-new' })}>{t.prepareSummary}</Button>}
      </Page>
    </>
  )
}
