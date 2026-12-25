// Everything the app keeps on this phone (localStorage; page images and audio in IndexedDB via lib/pagestore).
// The sample record (Nadia) is loaded only when the person chooses it, or by a preview link, and can be removed in one tap.
import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import * as D from './data'
import type { DocKind, L, PersonId, Range, Result } from './data'
import { previewQuery, PREVIEW } from './lib/preview'

export type Region = 'sa' | 'us'
export type ConsentKey = 'storage' | 'ai' | 'abroad' | 'recording' | 'family' | 'family-withdrawn'
export type Consent = { id: string; key: ConsentKey; on: boolean; text: string; version: string; at: string; person?: string }

export type Person = { id: string; name: L; short: L; relation: 'self' | 'daughter' | 'son' | 'father' | 'mother' | 'spouse' | 'other'; born?: string; photo?: string; bloodType?: string; emergency?: { name: string; phone: string }
  /** For the emergency room, all typed by the person (the cover says so). */
  er?: ErInfo; agreement?: { by: 'self' | 'guardian'; at: string } | null }
export type ErInfo = {
  implants?: string; surgeries?: string; pregnant?: 'yes' | 'no'; baseline?: string; language?: string; insurance?: string
  doctor?: { name: string; phone: string }; decider?: { name: string; relation: string; phone: string }
  /** A form about their wishes that the person already signed, kept as one of their documents. */
  wishesDoc?: string
}
export type ReadValue = {
  id: string; kind: 'lab' | 'med' | 'allergy' | 'condition'; label: string; value: string; unit?: string; range?: string; flag?: string | null
  page: number; box?: [number, number, number, number]; status: 'pending' | 'ok' | 'fixed' | 'removed'; original?: string
}
export type Doc = { id: string; person: string; kind: DocKind; title: L; source: L; date: string; pages: number; origin: 'sample' | 'upload' | 'link' | 'hospital'; values?: ReadValue[]; pagesKey?: string; sampleImage?: string; added: string; hash?: string }
export type JobError = 'offline' | 'locked' | 'unsupported' | 'big' | 'empty' | 'unreadable' | 'nothing' | 'service' | 'no-ai' | 'needs-code' | 'needs-abroad'
export type Job = {
  id: string; person: string; kind: DocKind; title: string; origin: Doc['origin']; pages: number; created: string
  stage: 'waiting' | 'sending' | 'reading' | 'check' | 'failed'; progress: number; error?: JobError
  values?: ReadValue[]; nameOnPaper?: string; duplicateOf?: string; date?: string; org?: string; link?: string; hash?: string
}
export type Med = { id: string; person: string; name: string; dose: L | string; printed?: string; doc?: string; by: 'doctor' | 'self'; prescriber?: L; date?: string; supply?: { days: number; start: string }; stopped?: { at: string } ; history: { at: string; what: L }[] }
export type Allergy = { id: string; person: string; name: L | string; reaction: L | string; doc?: string; by: 'doc' | 'self' }
export type Condition = { id: string; person: string; name: L | string; doc?: string; by: 'doc' | 'self' }
export type Appt = { id: string; person: string; doctor: L | string; place?: string; date: string; time?: string; reminder: boolean }
export type NoteLine = { text: L | string; t?: number }
export type NoteSection = { id: 'reason' | 'said' | 'meds' | 'tests' | 'next'; lines: NoteLine[]; check: 'pending' | 'ok' | 'fixed' }
export type Visit = {
  id: string; person: string; doctor: L | string; date: string; seconds: number
  consent?: { text: string; version: string; at: string; lang: 'en' | 'ar' } ; typed?: boolean
  status: 'preparing' | 'failed' | 'check' | 'saved'; sections: NoteSection[]
  /** Why the note couldn't be made, so the screen can say it and offer the fix. */
  why?: 'code' | 'offline' | 'consent' | 'audio' | 'busy' | 'server'; audio: 'kept' | 'deleted' | 'none'; sample?: boolean
}
export type BriefQ = { id: string; text: string; selected: boolean; own?: boolean }
export type Expiry = '24h' | '7d' | 'once' | 'manual'
export type BriefLink = { id: string; owner: string; url: string; code: string; expiresAt: string; revoked: boolean; opens: { at: string; device: string }[]; expiry?: Expiry; views?: number; usedUp?: boolean }
export type Brief = {
  id: string; person: string; created: string; lang: 'en' | 'ar' | 'both'; days: 0 | 30 | 90 | 365; note: string; appt?: string
  /** Dates the person chose themselves (YYYY-MM-DD, both ends included). When set, `days` is ignored. */
  from?: string; to?: string
  /** Quick visit brief (one page) or full medical packet (cover sheet plus the original documents). Old briefs have none: a brief. */
  type?: 'brief' | 'packet'; docs?: string[]; expiry?: Expiry
  /** Packet: attached whatever the dates. */
  lastEcg?: boolean; discharge?: boolean
  include: { allergies: boolean; meds: boolean; labs: boolean; visits: boolean }; questions: BriefQ[]; checked: boolean; status: 'draft' | 'ready'; links: BriefLink[]
}
export type Chat = { id: string; person: string; q: string; at: string; answer?: Answer; status: 'loading' | 'done' | 'failed' | 'offline' | 'no-ai' | 'needs-code' }
export type Answer = { kind: 'found' | 'not-found' | 'emergency' | 'no-advice'; parts: { text: L; src?: { doc: string; page: number } }[]; flag?: { what: L; mental: boolean } }
export type Notice = { id: string; at: string; title: L; body: L; read: boolean; go?: string }
export type Account = {
  stage: 'welcome' | 'onboarding' | 'signin' | 'code' | 'privacy' | 'setup' | 'security' | 'ready'
  contact?: string; method?: 'email' | 'phone'; region: Region; pin?: string; faceId: boolean; locked: boolean; expired?: boolean
  sample: boolean; selfName?: L; selfBorn?: string; devices: number; deletion?: string
}
export type State = {
  account: Account; consents: Consent[]; people: Person[]; docs: Doc[]; jobs: Job[]; meds: Med[]; allergies: Allergy[]; conditions: Condition[]
  appts: Appt[]; visits: Visit[]; briefs: Brief[]; chats: Chat[]; notices: Notice[]; mismatches: number; reports: number
  notifications: { results: boolean; visits: boolean; reminders: boolean }
}

export const uid = () => Math.random().toString(36).slice(2, 10)
const now = () => new Date().toISOString()
export const CONSENT_VERSION = '2026-12-22'

// ---------------------------------------------------------------- the sample record
const SAMPLE_PAGE = '/samples/metabolic-panel-p1.svg'
export function sampleState(): Pick<State, 'people' | 'docs' | 'meds' | 'allergies' | 'conditions' | 'appts' | 'visits' | 'notices'> {
  const people: Person[] = D.people.map((p) => ({ id: p.id, name: p.name, short: p.short, relation: p.relation, born: p.born, agreement: p.relation === 'self' ? null : { by: p.relation === 'daughter' ? 'guardian' : 'self', at: '2026-09-01T09:00:00Z' } }))
  const docs: Doc[] = D.docs.map((d) => ({ ...d, person: 'nadia', origin: 'sample', added: d.date + 'T10:00:00Z', ...(d.id === 'd01' ? { sampleImage: SAMPLE_PAGE } : {}) }))
  const meds: Med[] = D.meds.map((m) => ({ ...m, person: 'nadia', history: m.by === 'self' ? [{ at: '2026-09-02', what: { en: 'Added by Nadia', ar: 'أضافته نادية' } }] : [{ at: m.date!, what: { en: 'Prescribed', ar: 'وُصف' } }] }))
  return {
    people, docs, meds,
    allergies: D.allergies.map((a) => ({ ...a, person: 'nadia', by: 'doc' })),
    conditions: D.conditions.map((c) => ({ ...c, person: 'nadia', by: 'doc' })),
    appts: [{ id: 'a1', person: 'nadia', doctor: D.doctors.layla, place: 'City Care Clinic', date: D.visits.next.date, time: '10:30', reminder: true }],
    visits: [{
      id: 'v1', person: 'nadia', doctor: D.doctors.rami, date: D.visits.last.date, seconds: 1094, sample: true, status: 'check', audio: 'none',
      consent: { text: 'Everyone in the room agreed to this recording.', version: CONSENT_VERSION, at: '2026-12-18T09:02:00Z', lang: 'en' },
      sections: [
        { id: 'reason', check: 'ok', lines: [{ text: { en: 'Follow-up for type 2 diabetes and the results of 14 December.', ar: 'متابعة السكري من النوع الثاني ونتائج 14 ديسمبر.' }, t: 12 }] },
        { id: 'said', check: 'ok', lines: [{ text: { en: 'Dr. Haddad read out the HbA1c of 5.9 % and the fasting glucose of 108 mg/dL.', ar: 'قرأ د. حداد نتيجة HbA1c ⁦5.9 %⁩ وسكر الدم الصائم 108 mg/dL.' }, t: 95 }] },
        { id: 'meds', check: 'ok', lines: [{ text: { en: 'Metformin 500 mg twice a day with meals and Atorvastatin 20 mg at night, as on the prescription.', ar: 'Metformin ⁦500 mg⁩ مرتين يوميًا مع الوجبات و Atorvastatin ⁦20 mg⁩ في الليل، كما في الوصفة.' }, t: 310 }] },
        { id: 'tests', check: 'pending', lines: [{ text: { en: 'Repeat fasting glucose in 3 months (March 2027).', ar: 'إعادة تحليل سكر الدم الصائم بعد 3 أشهر (مارس 2027).' }, t: 702 }] },
        { id: 'next', check: 'ok', lines: [{ text: { en: 'Next visit with Dr. Layla Khoury on 12 January 2027.', ar: 'الزيارة القادمة مع د. ليلى خوري في 12 يناير 2027.' }, t: 1010 }] },
      ],
    }],
    notices: [
      { id: 'n1', at: '2026-12-21T08:10:00Z', title: { en: 'A visit note is ready to check', ar: 'ملاحظة زيارة جاهزة للمراجعة' }, body: { en: 'Open Medora to check it.', ar: 'افتح ميدورا لمراجعتها.' }, read: false, go: 'visit:v1' },
      { id: 'n2', at: '2026-12-14T16:40:00Z', title: { en: 'A new result is ready', ar: 'نتيجة جديدة جاهزة' }, body: { en: 'Open Medora to see it.', ar: 'افتح ميدورا لرؤيتها.' }, read: false, go: 'labs' },
      { id: 'n3', at: '2026-12-10T09:00:00Z', title: { en: 'Reminder', ar: 'تذكير' }, body: { en: 'Open Medora to see it.', ar: 'افتح ميدورا لرؤيته.' }, read: true },
    ],
  }
}

/** The sample's extracted values for d01, with their places on the sample page image (percent boxes). */
export const SAMPLE_VALUES: ReadValue[] = [
  { id: 'v-g', kind: 'lab', label: 'Glucose, fasting', value: '108', unit: 'mg/dL', range: '70–99', flag: null, page: 1, box: [6, 41.2, 88, 4.2], status: 'ok' },
  { id: 'v-a', kind: 'lab', label: 'Hemoglobin A1c', value: '5.9', unit: '%', range: '< 6.5', flag: null, page: 1, box: [6, 46.2, 88, 4.2], status: 'ok' },
  { id: 'v-l', kind: 'lab', label: 'LDL cholesterol', value: '94', unit: 'mg/dL', range: '< 100', flag: null, page: 1, box: [6, 51.2, 88, 4.2], status: 'ok' },
  { id: 'v-e', kind: 'lab', label: 'eGFR', value: '98', unit: 'mL/min', range: '≥ 90', flag: null, page: 1, box: [6, 56.2, 88, 4.2], status: 'ok' },
]
export const SAMPLE_PAGE_IMAGE = SAMPLE_PAGE

function fresh(sample: boolean, ready: boolean): State {
  const s = sample ? sampleState() : { people: [{ id: 'nadia', name: { en: 'Me', ar: 'أنا' }, short: { en: 'Me', ar: 'أنا' }, relation: 'self' as const, agreement: null }], docs: [], meds: [], allergies: [], conditions: [], appts: [], visits: [], notices: [] }
  const consents: Consent[] = ready ? (['storage', 'ai'] as const).map((k) => ({ id: uid(), key: k, on: true, text: CONSENT_TEXT[k].en, version: CONSENT_VERSION, at: '2026-09-01T09:00:00Z' })) : []
  return {
    account: { stage: ready ? 'ready' : 'welcome', region: 'sa', faceId: false, locked: false, sample, devices: 2, contact: ready ? 'nadia.mansoor@mail.org' : undefined, method: 'email' },
    consents, ...s, jobs: [], briefs: [], chats: [], mismatches: 0, reports: 0,
    notifications: { results: true, visits: true, reminders: true },
  }
}

export const CONSENT_TEXT: Record<'storage' | 'ai' | 'abroad', L> = {
  storage: { en: 'Medora keeps the documents you add, and what is read from them, in your account. You can export or delete them at any time.', ar: 'يحفظ ميدورا المستندات التي تضيفها وما يُقرأ منها في حسابك. يمكنك تصديرها أو حذفها في أي وقت.' },
  ai: { en: 'Medora sends your documents, questions and visit recordings to its AI service to read them and answer. The AI service does not keep them.', ar: 'يرسل ميدورا مستنداتك وأسئلتك وتسجيلات زياراتك إلى خدمة الذكاء الاصطناعي لقراءتها والإجابة عنها. لا تحتفظ الخدمة بها.' },
  abroad: { en: 'Medora may process your documents on servers outside your region.', ar: 'قد يعالج ميدورا مستنداتك على خوادم خارج منطقتك.' },
}

// ---------------------------------------------------------------- the store
const KEY = 'medora.v8.state'
function load(): State {
  const q = previewQuery
  // Preview links (?r=… or ?demo=1) open the sample record, signed in; ?demo=new starts from the first screen.
  if (q.get('demo') === 'new') return fresh(false, false)
  if (q.has('r') || q.get('demo') === '1') {
    const s = fresh(true, true)
    if (q.get('ai') === 'off') s.consents = s.consents.filter((c) => c.key !== 'ai')
    for (const k of (q.get('seed') ?? '').split(',').filter(Boolean)) seed(s, k)
    const acct = q.get('acct')
    if (acct === 'lock') s.account = { ...s.account, pin: 'x', locked: true }
    else if (acct) { s.account = { ...s.account, stage: acct as Account['stage'], expired: q.get('expired') === '1' }; if (['welcome', 'onboarding', 'signin', 'code', 'setup', 'privacy', 'security'].includes(acct)) s.consents = [] }
    return s
  }
  try { const s = JSON.parse(localStorage.getItem(KEY) || 'null'); if (s?.account) return { ...fresh(false, false), ...s, jobs: (s.jobs as Job[]).map((j) => (j.stage === 'sending' || j.stage === 'reading' ? { ...j, stage: 'failed', error: 'service' } : j)) } } catch { /* start fresh */ }
  return fresh(false, false)
}

/** Preview and test links only (?r=…&seed=…): put the sample record in a given state. */
function seed(s: State, k: string) {
  const at = '2026-12-22T09:00:00Z'
  const job = (id: string, p: Partial<Job>): Job => ({ id, person: 'nadia', kind: 'lab', title: 'Metabolic panel', origin: 'upload', pages: 1, created: at, stage: 'check', progress: 1, ...p })
  const vals = () => SAMPLE_VALUES.map((v) => ({ ...v, status: 'pending' as const }))
  if (k === 'check') s.jobs.push(job('sample-test', { values: vals(), nameOnPaper: 'Nadia Al-Mansoor', date: '2026-12-14', org: 'City Diagnostics' }))
  if (k === 'check-name') s.jobs.push(job('sample-test', { values: vals(), nameOnPaper: 'Sara Ahmed', date: '2026-12-14', org: 'City Diagnostics' }))
  if (k === 'jobs') s.jobs.push(job('j1', { stage: 'reading', title: 'Lab result' }), job('j2', { stage: 'waiting', title: 'Prescription', kind: 'prescription' }), job('j3', { stage: 'failed', error: 'needs-code', title: 'Lab result' }))
  if (k === 'critical') s.docs.unshift({ id: 'd13', person: 'nadia', kind: 'lab', title: { en: 'Potassium result', ar: 'نتيجة البوتاسيوم' }, source: D.LAB, date: '2026-12-21', pages: 1, origin: 'upload', added: at, values: [{ id: 'k1', kind: 'lab', label: 'Potassium', value: '6.9', unit: 'mmol/L', range: '3.5–5.1', flag: 'CRITICAL', page: 1, status: 'ok' }] })
  if (k === 'visit-failed') s.visits.push({ id: 'v2', person: 'nadia', doctor: D.doctors.layla, date: '2026-12-22', seconds: 640, status: 'failed', sections: [], audio: 'none' })
  if (k === 'visit-saved') s.visits = s.visits.map((v) => ({ ...v, status: 'saved', sections: v.sections.map((x) => ({ ...x, check: 'ok' })) }))
  if (k === 'packet' || k === 'packet-ready') s.briefs.push({ id: 'p1', person: 'nadia', created: at, lang: 'en', days: 365, note: '', type: 'packet', docs: ['d01', 'd03', 'd05', 'd11'], expiry: '24h', include: { allergies: true, meds: true, labs: true, visits: true }, questions: [], checked: k === 'packet-ready', status: k === 'packet-ready' ? 'ready' : 'draft', links: [] })
  if (k === 'brief' || k === 'brief-ready' || k === 'brief-both') s.briefs.push({ id: 'b1', person: 'nadia', created: at, lang: k === 'brief-both' ? 'both' : 'en', days: 90, note: '', appt: 'a1', include: { allergies: true, meds: true, labs: true, visits: true }, questions: [{ id: 'q1', text: 'Can we talk about my fasting glucose of 108 mg/dL?', selected: true }], checked: k !== 'brief', status: k !== 'brief' ? 'ready' : 'draft', links: [] })
  if (k === 'chats') s.chats.push(
    { id: 'c1', person: 'nadia', q: 'What was my last HbA1c?', at, status: 'done', answer: { kind: 'found', parts: [{ text: { en: 'Your HbA1c on 14 December 2026 was 5.9 %. That is within the lab’s range.', ar: 'كانت نتيجة الهيموغلوبين السكري في 14 ديسمبر 2026: ⁦5.9 %⁩. وهي ضمن نطاق المختبر.' }, src: { doc: 'd01', page: 1 } }] } },
    { id: 'c2', person: 'nadia', q: 'Should I stop taking Metformin?', at, status: 'done', answer: { kind: 'no-advice', parts: [{ text: { en: 'Medora can’t advise on starting, stopping or changing a medicine. Please ask your doctor or pharmacist.', ar: 'لا يستطيع ميدورا النصح ببدء دواء أو إيقافه أو تغييره. يُرجى سؤال طبيبك أو الصيدلي.' } }] } },
    { id: 'c3', person: 'nadia', q: 'What did my eye doctor say about my retina?', at, status: 'done', answer: { kind: 'not-found', parts: [{ text: { en: 'This isn’t in Nadia’s documents.', ar: 'هذا غير موجود في مستندات نادية.' } }] } },
    { id: 'c4', person: 'nadia', q: 'Explain my cholesterol', at, status: 'failed' },
  )
  if (k === 'emergency') s.chats.push({ id: 'c5', person: 'nadia', q: 'I have chest pain right now', at, status: 'done', answer: { kind: 'emergency', parts: [], flag: { what: { en: 'chest pain or pressure', ar: 'ألم أو ضغط في الصدر' }, mental: false } } })
}

type Store = State & {
  set: (fn: (s: State) => State) => void
  consentOn: (k: ConsentKey) => boolean
  setConsent: (k: 'storage' | 'ai' | 'abroad', on: boolean, lang: 'en' | 'ar') => void
  loadSample: () => void; removeSample: () => void
  notify: (title: L, body: L, go?: string) => void
  results: (person: string) => Result[]
  online: boolean; setOnlineOverride: (v: boolean | null) => void
  code: string; setCode: (c: string) => void
}
const Ctx = createContext<Store>(null!)

/** The access code as saved right now (a code typed a moment ago is not yet in an older copy of the store). */
export const currentCode = () => localStorage.getItem('medora.code') || ''

export function StoreProvider({ children }: { children: ReactNode }) {
  const [s, setS] = useState(load)
  const [online, setOnline] = useState(navigator.onLine)
  const [override, setOverride] = useState<boolean | null>(() => (previewQuery.get('offline') === '1' ? false : null))
  const [code, setCodeS] = useState(() => localStorage.getItem('medora.code') || sessionStorage.getItem('medora.code') || '')
  useEffect(() => { if (!PREVIEW) localStorage.setItem(KEY, JSON.stringify({ ...s, jobs: s.jobs })) }, [s])
  useEffect(() => {
    const on = () => setOnline(true), off = () => setOnline(false)
    addEventListener('online', on); addEventListener('offline', off)
    return () => { removeEventListener('online', on); removeEventListener('offline', off) }
  }, [])
  const ref = useRef(s); ref.current = s
  const store = useMemo<Store>(() => ({
    ...s,
    set: (fn) => setS(fn),
    consentOn: (k) => { const last = [...s.consents].reverse().find((c) => c.key === k); return Boolean(last?.on) },
    setConsent: (k, on, lang) => setS((o) => ({ ...o, consents: [...o.consents, { id: uid(), key: k, on, text: CONSENT_TEXT[k][lang], version: CONSENT_VERSION, at: now() }] })),
    loadSample: () => setS((o) => ({ ...o, ...sampleState(), account: { ...o.account, sample: true } })),
    removeSample: () => setS((o) => ({
      ...o, account: { ...o.account, sample: false },
      people: [{ id: 'nadia', name: o.account.selfName ?? { en: 'Me', ar: 'أنا' }, short: o.account.selfName ?? { en: 'Me', ar: 'أنا' }, relation: 'self', born: o.account.selfBorn, agreement: null }, ...o.people.filter((p) => !D.people.some((d) => d.id === p.id))],
      docs: o.docs.filter((d) => d.origin !== 'sample'), meds: o.meds.filter((m) => !D.meds.some((x) => x.id === m.id)),
      allergies: o.allergies.filter((a) => a.by === 'self' && !D.allergies.some((x) => x.id === a.id)), conditions: o.conditions.filter((c) => !D.conditions.some((x) => x.id === c.id)),
      appts: o.appts.filter((a) => a.id !== 'a1'), visits: o.visits.filter((v) => !v.sample), notices: o.notices.filter((n) => !['n1', 'n2', 'n3'].includes(n.id)),
    })),
    notify: (title, body, go) => setS((o) => ({ ...o, notices: [{ id: uid(), at: now(), title, body, read: false, go }, ...o.notices] })),
    results: (person) => resultsFor(ref.current, person),
    online: override ?? online, setOnlineOverride: setOverride,
    code, setCode: (c) => { setCodeS(c); sessionStorage.removeItem('medora.code'); if (c) localStorage.setItem('medora.code', c); else localStorage.removeItem('medora.code') },
  }), [s, online, override, code])
  return <Ctx.Provider value={store}>{children}</Ctx.Provider>
}
export const useStore = () => useContext(Ctx)

// ---------------------------------------------------------------- results from documents
/** The sample's results plus every lab value the person checked on documents they added. */
export function resultsFor(s: State, person: string): Result[] {
  const sample = s.account.sample && person === 'nadia' && s.docs.some((d) => d.id === 'd01') ? D.results : []
  const extra: Result[] = []
  for (const d of s.docs.filter((x) => x.person === person && x.origin !== 'sample')) {
    for (const v of d.values ?? []) {
      if (v.kind !== 'lab' || v.status === 'removed') continue
      const n = parseFloat(v.value.replace(',', '.'))
      if (!isFinite(n)) continue
      extra.push({
        id: `${d.id}:${v.id}`, name: { en: v.label, ar: v.label }, en: v.label, value: n, unit: v.unit ?? '', range: parseRange(v.range),
        flag: v.flag ?? null, critical: /crit|panic|حرج/i.test(v.flag ?? ''), doc: d.id, page: v.page, line: `${v.label}   ${v.value} ${v.unit ?? ''}   ${v.range ?? ''}`,
        measures: { en: '', ar: '' }, dp: (v.value.split('.')[1] ?? '').length, history: [{ date: d.date, value: n, doc: d.id }],
      })
    }
  }
  return [...sample, ...extra]
}
export function parseRange(r?: string): Range {
  if (!r) return {}
  const t = r.replace(/\s/g, '').replace(',', '.')
  let m = t.match(/^(-?[\d.]+)[-–](-?[\d.]+)/); if (m) return { lo: +m[1], hi: +m[2] }
  m = t.match(/^(<|≤|<=)([\d.]+)/); if (m) return { lt: +m[2] }
  m = t.match(/^(>|≥|>=)([\d.]+)/); if (m) return { ge: +m[2] }
  return {}
}
export const personOf = (s: State, id: string) => s.people.find((p) => p.id === id) ?? s.people[0]
export type { PersonId }
