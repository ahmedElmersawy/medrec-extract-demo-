// Stage 4 (Ask). Answers come only from this person's documents and every statement shows its source.
// Rules in code run first: an emergency sign shows the emergency number and nothing else; a question about
// starting, stopping or changing a medicine is not advised on; a value the AI gives that does not match the
// document is replaced and the mismatch is counted.
import { Flag, History, Phone, Send, Trash2, TriangleAlert, Volume2, X } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { CodeBox, BackHeader, Header, Page } from '../chrome'
import { status } from '../data'
import { useT } from '../i18n'
import { api } from '../lib/api'
import { defineTerm, TERM_RE } from '../lib/glossary'
import { EMERGENCY, redFlag } from '../lib/redflags'
import { useNav } from '../nav'
import { currentCode, uid, useStore, type Answer, type Chat } from '../store'
import type { Range } from '../data'
import { Button, Card, cx, Loading, Notice, Row, RowGroup, usePerson } from '../ui'
import type { L } from '../data'

const EXAMPLES: [string, string][] = [
  ['What was my last HbA1c?', 'ما آخر نتيجة HbA1c عندي؟'],
  ['Which medicines am I taking?', 'ما الأدوية التي أتناولها؟'],
  ['When is my next appointment?', 'متى موعدي القادم؟'],
]
const ADVICE = /\b(stop|start|quit|skip|double|increase|decrease|reduce|change|switch|swap|lower|raise)\b.*\b(medicine|medication|pill|dose|tablet|metformin|atorvastatin|lisinopril|insulin|statin|vitamin)|should i (take|stop)|أوقف|اوقف|أترك|اترك|أزيد|ازيد|أقلل|اقلل|أغير|اغير|أبدأ|ابدأ/i
const RES_WORDS: [RegExp, string][] = [[/a1c|hba1c|تراكمي|الهيموغلوبين السكري/i, 'hba1c'], [/glucose|sugar|سكر/i, 'glucose'], [/ldl|cholesterol|كوليسترول/i, 'ldl'], [/egfr|kidney|كلى|كلية/i, 'egfr']]
const both = (en: string, ar: string): L => ({ en, ar })

/** What code can answer from the record without AI. Returns null when the question needs the AI service. */
function answerByCode(q: string, st: ReturnType<typeof useStore>, person: string, f: ReturnType<typeof useT>['fmt']): Answer | null {
  const results = st.results(person)
  const docT = (id: string) => st.docs.find((d) => d.id === id)
  if (ADVICE.test(q)) return { kind: 'no-advice', parts: [{ text: both('Medora can’t advise on starting, stopping or changing a medicine. Please ask your doctor or pharmacist.', 'لا يستطيع ميدورا النصح ببدء دواء أو إيقافه أو تغييره. يُرجى سؤال طبيبك أو الصيدلي.') }] }
  const hit = RES_WORDS.find(([re]) => re.test(q))
  if (hit) {
    const r = results.find((x) => x.id === hit[1] || x.en.toLowerCase().includes(hit[1]))
    if (!r) return null
    const s = status(r)
    const where = { en: s === 'within' ? "within the lab's range" : s === 'above' ? "above the lab's range" : "below the lab's range", ar: s === 'within' ? 'ضمن نطاق المختبر' : s === 'above' ? 'أعلى من نطاق المختبر' : 'أقل من نطاق المختبر' }
    const d = docT(r.doc)!
    const v = `${f.num(r.value, r.dp)} ${r.unit}`
    const parts: Answer['parts'] = [{ text: both(`Your ${r.en} on ${f.date(d.date)} was ${v}. That is ${where.en}${r.flag ? `, and the lab printed “${r.flag}”` : ''}.`, `كانت نتيجة ${r.name.ar} في ${f.date(d.date)}: ⁦${v}⁩. وهي ${where.ar}${r.flag ? `، وطبع المختبر «${r.flag}»` : ''}.`), src: { doc: r.doc, page: r.page } }]
    if (r.history.length > 1) {
      const first = r.history[0]
      parts.push({ text: both(`The earliest in the record is ${f.num(first.value, r.dp)} ${r.unit} on ${f.date(first.date)}.`, `أقدم نتيجة في السجل ${f.num(first.value, r.dp)} ${r.unit} في ${f.date(first.date)}.`), src: { doc: first.doc, page: 1 } })
    }
    return { kind: 'found', parts }
  }
  if (/medicine|medication|taking|pills|دواء|أدوي|ادوي|علاج/i.test(q)) {
    const meds = st.meds.filter((m) => m.person === person && !m.stopped)
    if (!meds.length) return { kind: 'not-found', parts: [{ text: both('There are no medicines in the record.', 'لا توجد أدوية في السجل.') }] }
    return { kind: 'found', parts: meds.map((m) => ({ text: both(`${m.name}: ${typeof m.dose === 'string' ? m.dose : m.dose.en}${m.by === 'self' ? ' (added by you)' : ''}.`, `${m.name}: ${typeof m.dose === 'string' ? m.dose : m.dose.ar}${m.by === 'self' ? ' (أضفته بنفسك)' : ''}.`), src: m.doc ? { doc: m.doc, page: 1 } : undefined })) }
  }
  if (/allerg|حساسية|تحسس/i.test(q)) {
    const al = st.allergies.filter((a) => a.person === person)
    if (!al.length) return { kind: 'not-found', parts: [{ text: both('There are no allergies in the record.', 'لا توجد حساسية في السجل.') }] }
    return { kind: 'found', parts: al.map((a) => ({ text: both(`Allergic to ${typeof a.name === 'string' ? a.name : a.name.en}${a.reaction ? ` (${typeof a.reaction === 'string' ? a.reaction : a.reaction.en})` : ''}.`, `حساسية من ${typeof a.name === 'string' ? a.name : a.name.ar}${a.reaction ? ` (${typeof a.reaction === 'string' ? a.reaction : a.reaction.ar})` : ''}.`), src: a.doc ? { doc: a.doc, page: 1 } : undefined })) }
  }
  if (/appointment|next visit|موعد|الزيارة القادمة/i.test(q)) {
    const a = st.appts.filter((x) => x.person === person).sort((x, y) => x.date.localeCompare(y.date))[0]
    if (!a) return { kind: 'not-found', parts: [{ text: both('There is no appointment in the record.', 'لا يوجد موعد في السجل.') }] }
    const doc = typeof a.doctor === 'string' ? both(a.doctor, a.doctor) : a.doctor
    return { kind: 'found', parts: [{ text: both(`With ${doc.en} on ${f.weekday(a.date)}${a.time ? ' at ' + a.time : ''}.`, `مع ${doc.ar} يوم ${f.weekday(a.date)}${a.time ? ' الساعة ' + a.time : ''}.`) }] }
  }
  return null
}

type Svc = { answer_type: string; answer?: string | null; blocks?: { kind: 'text' | 'results' | 'unconfirmed'; text: string | null; results: { test: string; value: string; unit: string | null; document_id: string; page: number | null; checked: string }[]; citations: number[] }[]; citations: { n: number; document_id: string; page?: number | null }[] }

// ---------------------------------------------------------------- Ask tab
/** Source marks such as [2] at the end of a sentence. */
const MARK = /\s*\[(\d+)\]/g
/** Split answer text into sentences with the source numbers each ends with. Text with no mark (a heading) is dropped later. */
function sentences(text: string) {
  const out: { text: string; marks: number[] }[] = []
  for (const line of text.split(/\n+/)) {
    // A sentence ends with its source marks ("… 5.9 %. [4]"), so split after the marks, never at a dot ("Dr.", "5.9").
    for (const raw of line.split(/(?<=\])\s+(?=[^\s[])/)) {
      const marks = [...raw.matchAll(/\[(\d+)\]/g)].map((x) => Number(x[1]))
      const clean = raw.replace(MARK, '').trim()
      if (clean) out.push({ text: clean, marks })
    }
  }
  return out
}

const rangeText = (r: Range) => (r.lo !== undefined && r.hi !== undefined ? `${r.lo} - ${r.hi}` : r.lt !== undefined ? `< ${r.lt}` : r.ge !== undefined ? `>= ${r.ge}` : null)
const AI_TYPE: Record<string, string> = { lab: 'laboratory_report', prescription: 'prescription', imaging: 'radiology_report', discharge: 'discharge_summary' }

/** The person's whole record as Layer 0 documents (one per source document), so every answer can cite its page.
 *  Results come with their earlier values, each under the document it was printed in. */
export function recordForAI(st: ReturnType<typeof useStore>, person: string) {
  const byDoc = new Map<string, { labs: object[]; medications: object[]; allergies: object[]; conditions: object[] }>()
  const slot = (doc: string) => { let x = byDoc.get(doc); if (!x) { x = { labs: [], medications: [], allergies: [], conditions: [] }; byDoc.set(doc, x) } return x }
  const docOf = new Map(st.docs.filter((d) => d.person === person).map((d) => [d.id, d]))
  for (const r of st.results(person)) {
    for (const h of r.history) {
      if (!docOf.has(h.doc)) continue
      const latest = h.doc === r.doc
      slot(h.doc).labs.push({ test_name: r.en, value: h.value.toFixed(r.dp), unit: r.unit || null, reference_range: rangeText(r.range), flag: latest ? r.flag : null, page: latest ? r.page : 1 })
    }
  }
  for (const d of docOf.values()) for (const v of d.values ?? []) {
    if (v.status === 'removed') continue
    if (v.kind === 'med') slot(d.id).medications.push({ name: v.label, dosage: v.value || null, page: v.page })
    if (v.kind === 'allergy') slot(d.id).allergies.push({ substance: v.label, reactions: v.value || null, page: v.page })
    if (v.kind === 'condition') slot(d.id).conditions.push({ name: v.label, page: v.page })
  }
  for (const m of st.meds.filter((x) => x.person === person && x.doc && docOf.has(x.doc) && !x.stopped)) slot(m.doc!).medications.push({ name: m.name, dosage: m.printed ?? (typeof m.dose === 'string' ? m.dose : m.dose.en), page: 1 })
  for (const a of st.allergies.filter((x) => x.person === person && x.doc && docOf.has(x.doc))) slot(a.doc!).allergies.push({ substance: typeof a.name === 'string' ? a.name : a.name.en, reactions: typeof a.reaction === 'string' ? a.reaction : a.reaction.en, page: 1 })
  for (const c of st.conditions.filter((x) => x.person === person && x.doc && docOf.has(x.doc))) slot(c.doc!).conditions.push({ name: typeof c.name === 'string' ? c.name : c.name.en, page: 1 })
  return [...byDoc.entries()].map(([id, x]) => {
    const d = docOf.get(id)!
    return { document_id: id, needs_review: false, extraction: { document_type: AI_TYPE[d.kind] ?? 'other', organization: d.source.en, report_date: d.date, ...x } }
  })
}

export function Ask() {
  const { tr, lang, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, short } = usePerson()
  const [q, setQ] = useState('')
  const end = useRef<HTMLDivElement>(null)
  const chats = st.chats.filter((c) => c.person === p.id)
  const region = st.account.region
  useEffect(() => { end.current?.scrollIntoView({ block: 'end' }) }, [chats.length])
  const patch = (id: string, c: Partial<Chat>) => st.set((o) => ({ ...o, chats: o.chats.map((x) => (x.id === id ? { ...x, ...c } : x)) }))
  const ask = async (text: string) => {
    const question = text.trim(); if (!question) return
    setQ('')
    const id = uid()
    const flag = redFlag(question)
    if (flag) { st.set((o) => ({ ...o, chats: [...o.chats, { id, person: p.id, q: question, at: new Date().toISOString(), status: 'done', answer: { kind: 'emergency', parts: [], flag: { what: flag.what, mental: flag.mental } } }] })); return }
    const byCode = answerByCode(question, st, p.id, fmt)
    st.set((o) => ({ ...o, chats: [...o.chats, { id, person: p.id, q: question, at: new Date().toISOString(), status: byCode ? 'done' : 'loading', answer: byCode ?? undefined }] }))
    if (byCode) return
    if (!st.consentOn('ai')) return patch(id, { status: 'no-ai' })
    if (!st.online) return patch(id, { status: 'offline' })
    if (!currentCode()) return patch(id, { status: 'needs-code' })
    const docs = recordForAI(st, p.id)
    if (!docs.length) return patch(id, { status: 'done', answer: { kind: 'not-found', parts: [{ text: both(`There are no documents in ${short}’s record yet.`, `لا توجد مستندات في سجل ${short} بعد.`) }] } })
    const r = await api<Svc>('/demo/ask', { code: currentCode(), consent: { store: st.consentOn('storage'), ai: true, abroad: st.consentOn('abroad') }, json: { question, language: lang, history: [], documents: docs, chunks: [] } })
    if (!r.ok) return patch(id, { status: r.error.kind === 'net' ? 'offline' : 'failed' })
    const d = r.data
    const say = (t: string) => both(t, t)
    if (d.answer_type === 'unavailable') return patch(id, { status: 'failed' })
    if (d.answer_type === 'not_in_record') return patch(id, { status: 'done', answer: { kind: 'not-found', parts: [{ text: both(`This isn’t in ${short}'s documents.`, `هذا غير موجود في مستندات ${short}.`) }] } })
    // Fixed sentences written by people on the service (doctor questions, small talk, urgent care): shown as written.
    if (d.answer_type === 'needs_doctor' || d.answer_type === 'urgent' || d.answer_type === 'chat') {
      const fixed = (d.answer ?? '').replace(MARK, '').trim()
      if (!fixed) return patch(id, { status: 'failed' })
      return patch(id, { status: 'done', answer: { kind: d.answer_type === 'chat' ? 'found' : 'no-advice', parts: [{ text: say(fixed) }] } })
    }
    // from_record: every sentence must point to a document, or it is not shown.
    const cite = (n?: number) => d.citations.find((x) => x.n === n)
    const parts: Answer['parts'] = []
    let mismatch = 0
    const addText = (text: string, n?: number) => {
      for (const sent of sentences(text)) {
        const c = cite(n ?? sent.marks[0])
        if (sent.text && c) parts.push({ text: say(sent.text), src: { doc: c.document_id, page: c.page ?? 1 } })
      }
    }
    for (const b of d.blocks ?? []) {
      if (b.kind === 'text' && b.text) addText(b.text, b.citations[0])
      for (const row of b.results ?? []) {
        if (row.checked === 'not_listed') { mismatch++; parts.push({ text: both('Medora couldn’t confirm this value. Open the document.', 'لم يتمكن ميدورا من تأكيد هذه القيمة. افتح المستند.'), src: { doc: row.document_id, page: row.page ?? 1 } }) }
        else parts.push({ text: say(`${row.test}: ${row.value}${row.unit ? ' ' + row.unit : ''}`), src: { doc: row.document_id, page: row.page ?? 1 } })
      }
    }
    if (!d.blocks?.length && d.answer) addText(d.answer)
    if (mismatch) st.set((o) => ({ ...o, mismatches: o.mismatches + mismatch }))
    patch(id, { status: 'done', answer: parts.length ? { kind: 'found', parts } : { kind: 'not-found', parts: [{ text: both(`This isn’t in ${short}'s documents.`, `هذا غير موجود في مستندات ${short}.`) }] } })
  }
  const last = chats[chats.length - 1]
  const emergencyOpen = last?.answer?.kind === 'emergency'
  return (
    <>
      <Header />
      <Page>
        <div className="flex items-start justify-between gap-3">
          <h1 className="text-h1 font-semibold">{tr('Ask', 'اسأل')}</h1>
          {chats.length > 0 && <button type="button" onClick={() => nav.go({ name: 'ask-history' })} className="inline-flex min-h-12 items-center gap-1.5 text-body font-semibold underline underline-offset-4"><History aria-hidden size={18} />{tr('Past questions', 'الأسئلة السابقة')}</button>}
        </div>
        <div className="mt-3"><Notice title={tr('Medora is not a doctor', 'ميدورا ليس طبيبًا')}>{tr(`It answers only from the documents in ${short}'s record, shows where each answer comes from, and can be wrong.`, `يجيب فقط من المستندات في سجل ${short}، ويُظهر مصدر كل إجابة، وقد يخطئ.`)}</Notice></div>
        {!st.consentOn('ai') && <div className="mt-3"><Notice tone="warn" title={tr('AI answers are turned off', 'إجابات الذكاء الاصطناعي متوقفة')}>{tr('Medora can still answer simple questions from the record. Turn AI on in Settings › Privacy for the rest.', 'لا يزال ميدورا يجيب عن الأسئلة البسيطة من السجل. فعّل الذكاء الاصطناعي من الإعدادات › الخصوصية لبقية الأسئلة.')}<Button className="mt-3 w-full" onClick={() => nav.go({ name: 'privacy' })}>{tr('Open privacy settings', 'فتح إعدادات الخصوصية')}</Button></Notice></div>}
        {chats.length === 0 && (
          <section className="mt-5" aria-labelledby="ex">
            <h2 id="ex" className="text-body font-semibold">{tr('You could ask', 'يمكنك أن تسأل')}</h2>
            <RowGroup className="mt-2">{EXAMPLES.map(([en, ar]) => <Row key={en} title={tr(en, ar)} onClick={() => void ask(tr(en, ar))} />)}</RowGroup>
          </section>
        )}
        <div className="mt-5 space-y-5">
          {chats.map((c) => <Turn key={c.id} c={c} region={region} onRetry={(x) => { st.set((o) => ({ ...o, chats: o.chats.filter((y) => y.id !== x.id) })); void ask(x.q) }} />)}
        </div>
        <div ref={end} className="h-24" />
      </Page>
      {!emergencyOpen && (
        <form aria-label={tr('Ask a question', 'اطرح سؤالًا')} onSubmit={(e) => { e.preventDefault(); void ask(q) }} className="fixed inset-x-0 bottom-[calc(77px+var(--sab))] z-20 border-t border-line bg-page/95 backdrop-blur-sm">
          <div className="mx-auto flex max-w-[480px] items-end gap-2 px-4 py-3">
            <label htmlFor="askq" className="sr-only">{tr('Your question', 'سؤالك')}</label>
            <textarea id="askq" rows={1} value={q} onChange={(e) => setQ(e.target.value)} dir="auto" placeholder={tr(`Ask about ${short}'s record`, `اسأل عن سجل ${short}`)}
              className="max-h-32 min-h-12 flex-1 resize-none rounded-xl border border-field bg-card px-4 py-3 text-body outline-none focus:border-mark" />
            <button type="submit" disabled={!q.trim()} aria-label={tr('Send', 'إرسال')} className="grid size-12 shrink-0 place-items-center rounded-full bg-accent text-white disabled:opacity-50"><Send aria-hidden size={20} className="rtl:-scale-x-100" /></button>
          </div>
        </form>
      )}
      {emergencyOpen && <div className="fixed inset-x-0 bottom-[calc(77px+var(--sab))] z-20 mx-auto max-w-[480px] px-4 py-3"><Button className="w-full" icon={X} onClick={() => st.set((o) => ({ ...o, chats: o.chats.filter((x) => x.id !== last.id) }))}>{tr('I’m safe. Close this', 'أنا بخير. إغلاق')}</Button></div>}
    </>
  )
}

function Words({ text }: { text: string }) {
  const { tr, l } = useT()
  const [open, setOpen] = useState<string | null>(null)
  const parts: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(TERM_RE)) {
    const w = m[0], i = m.index ?? 0
    if (!defineTerm(w)) continue
    parts.push(text.slice(last, i))
    parts.push(<button key={i} type="button" onClick={() => setOpen(open === w ? null : w)} aria-expanded={open === w} className="-mx-2.5 px-2.5 py-[11px] underline decoration-dotted decoration-2 underline-offset-4">{w}</button>)
    last = i + w.length
  }
  parts.push(text.slice(last))
  const def = open ? defineTerm(open) : null
  return (
    <>
      <span>{parts}</span>
      {def && <span role="note" className="mt-2 block rounded-xl bg-tint px-3 py-2 text-meta"><b className="font-semibold">{l(def.name)}</b>: {l(def.about)} <span className="text-ink-2">({tr('Medora’s word list, not about your result', 'من قائمة كلمات ميدورا، وليس عن نتيجتك')})</span></span>}
    </>
  )
}

function Turn({ c, region, onRetry }: { c: Chat; region: 'sa' | 'us'; onRetry?: (c: Chat) => void }) {
  const { tr, l, lang, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const [reported, setReported] = useState(false)
  const a = c.answer
  const speak = () => {
    if (!a || !('speechSynthesis' in window)) return
    speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(a.parts.map((x) => l(x.text)).join(' '))
    u.lang = lang === 'ar' ? 'ar-SA' : 'en-US'; speechSynthesis.speak(u)
  }
  const E = EMERGENCY[region]
  return (
    <article>
      <p dir="auto" className="ms-auto w-fit max-w-[85%] rounded-2xl rounded-ee-md bg-tint px-4 py-3 text-body">{c.q}</p>
      <div className="mt-3">
        {c.status === 'loading' && <Loading text={tr('Looking in the record…', 'جارٍ البحث في السجل…')} />}
        {c.status === 'offline' && <Notice tone="warn" title={tr('No connection', 'لا يوجد اتصال')}>{tr('Ask again when you are back online.', 'اسأل مرة أخرى عند عودة الاتصال.')}</Notice>}
        {c.status === 'failed' && <Notice tone="err" title={tr('Medora couldn’t answer this time', 'لم يتمكن ميدورا من الإجابة هذه المرة')}>{tr('Try asking again in a minute.', 'جرّب السؤال مرة أخرى بعد دقيقة.')}</Notice>}
        {c.status === 'needs-code' && <><Notice tone="warn" title={tr('This needs Medora’s AI, which needs the test access code', 'هذا يحتاج إلى الذكاء الاصطناعي في ميدورا، ويحتاج إلى رمز التجربة')} /><CodeBox className="mt-3" onSaved={() => onRetry?.(c)} /></>}
        {c.status === 'no-ai' && <Notice tone="warn" title={tr('This needs AI answers, which are turned off', 'هذا يحتاج إلى إجابات الذكاء الاصطناعي، وهي متوقفة')} />}
        {a?.kind === 'emergency' && a.flag && (
          <div role="alert" className="rounded-card bg-err-bg px-4 py-4 text-err">
            <p className="flex items-start gap-2 text-lead font-semibold"><TriangleAlert aria-hidden size={24} className="shrink-0" />{a.flag.mental ? tr('If you might hurt yourself, call now', 'إن كنت قد تؤذي نفسك فاتصل الآن') : tr(`This may be an emergency: ${a.flag.what.en}`, `قد تكون هذه حالة طارئة: ${a.flag.what.ar}`)}</p>
            <a href={`tel:${a.flag.mental ? E.mental.number : E.number}`} className="mt-3 flex min-h-12 items-center justify-center gap-2 rounded-full bg-err-fill px-5 text-lead font-semibold text-white"><Phone aria-hidden size={22} />{tr(`Call ${a.flag.mental ? E.mental.number : E.number}`, `اتصل بـ ${a.flag.mental ? E.mental.number : E.number}`)}</a>
            <p className="mt-2 text-body">{l(a.flag.mental ? E.mental.label : E.label)}</p>
            {!a.flag.mental && <a href={`tel:${E.mental.number}`} className="mt-1 inline-flex min-h-12 items-center text-body font-semibold underline underline-offset-4">{tr(`For mental health crises: ${E.mental.number}`, `لأزمات الصحة النفسية: ${E.mental.number}`)}</a>}
          </div>
        )}
        {a && a.kind !== 'emergency' && (
          <Card className={cx('px-4 py-4', a.kind === 'no-advice' && 'border-warn')}>
            {a.kind === 'no-advice' && <p className="mb-2 text-meta font-semibold text-warn">{tr('Medora does not give medicine advice', 'لا يقدّم ميدورا نصائح دوائية')}</p>}
            <div className="space-y-3">
              {a.parts.map((x, i) => {
                const d = x.src && st.docs.find((dd) => dd.id === x.src!.doc)
                return (
                  <div key={i}>
                    <p dir="auto" className="text-body"><Words text={l(x.text)} /></p>
                    {d && <button type="button" onClick={() => nav.setTab('records', { name: 'doc', id: d.id })} className="mt-0.5 inline-flex min-h-12 items-center text-start text-meta font-semibold underline underline-offset-4">{tr('Source', 'المصدر')}: {l(d.title)} · {fmt.date(d.date)} · {tr(`page ${x.src!.page}`, `صفحة ${fmt.int(x.src!.page)}`)}</button>}
                    {x.src && !d && <p className="text-meta text-ink-2">{tr('Source: added by you', 'المصدر: أضفته بنفسك')}</p>}
                  </div>
                )
              })}
            </div>
            {a.kind === 'not-found' && <p className="mt-3 text-meta text-ink-2">{tr('Medora does not guess. Ask your doctor, or add the document that has the answer.', 'ميدورا لا يخمّن. اسأل طبيبك، أو أضف المستند الذي فيه الإجابة.')}</p>}
            <div className="mt-3 flex flex-wrap gap-x-2 border-t border-line pt-2">
              <button type="button" onClick={speak} className="inline-flex min-h-12 items-center gap-1.5 px-1 text-meta font-semibold"><Volume2 aria-hidden size={18} />{tr('Read aloud', 'قراءة بصوت مسموع')}</button>
              <button type="button" disabled={reported} onClick={() => { setReported(true); st.set((o) => ({ ...o, reports: o.reports + 1 })) }} className="inline-flex min-h-12 items-center gap-1.5 px-1 text-meta font-semibold disabled:opacity-70"><Flag aria-hidden size={18} />{reported ? tr('Thanks. Marked as a mistake', 'شكرًا. عُلّمت كخطأ') : tr('Report a mistake', 'الإبلاغ عن خطأ')}</button>
            </div>
          </Card>
        )}
      </div>
    </article>
  )
}

export function AskHistory() {
  const { tr, fmt } = useT()
  const st = useStore()
  const { p } = usePerson()
  const [confirm, setConfirm] = useState(false)
  const list = st.chats.filter((c) => c.person === p.id).slice().reverse()
  return (
    <>
      <BackHeader label={tr('Ask', 'اسأل')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Past questions', 'الأسئلة السابقة')}</h1>
        <p className="mt-1 text-body text-ink-2">{tr('Kept on this phone only.', 'محفوظة على هذا الهاتف فقط.')}</p>
        {list.length ? (
          <ul className="mt-4 divide-y divide-line rounded-card border border-line bg-card">
            {list.map((c) => (
              <li key={c.id} className="flex items-center gap-2 ps-4">
                <div className="min-w-0 flex-1 py-3"><p dir="auto" className="text-body">{c.q}</p><p className="text-meta text-ink-2">{fmt.date(c.at.slice(0, 10))}</p></div>
                <button type="button" aria-label={tr('Delete this question', 'حذف هذا السؤال')} onClick={() => st.set((o) => ({ ...o, chats: o.chats.filter((x) => x.id !== c.id) }))} className="grid size-12 shrink-0 place-items-center text-err"><Trash2 aria-hidden size={20} /></button>
              </li>
            ))}
          </ul>
        ) : <p className="mt-4 text-body">{tr('No questions yet.', 'لا توجد أسئلة بعد.')}</p>}
        {list.length > 0 && (!confirm ? <Button icon={Trash2} className="mt-5 w-full" onClick={() => setConfirm(true)}>{tr('Delete all', 'حذف الكل')}</Button> : (
          <div className="mt-5"><Notice tone="err" title={tr('Delete every question and answer?', 'حذف كل الأسئلة والإجابات؟')}><div className="mt-2 flex gap-2"><Button className="flex-1" onClick={() => { st.set((o) => ({ ...o, chats: o.chats.filter((x) => x.person !== p.id) })); setConfirm(false) }}>{tr('Delete all', 'حذف الكل')}</Button><Button className="flex-1" onClick={() => setConfirm(false)}>{tr('Cancel', 'إلغاء')}</Button></div></Notice></div>
        ))}
      </Page>
    </>
  )
}
