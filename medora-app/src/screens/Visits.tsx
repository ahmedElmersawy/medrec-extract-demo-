// Stage 3: recording a visit. Consent first (saved with its text, version and time), then the microphone, then
// recording in 1-second pieces kept on this phone. The note is a draft until every part is checked.
import { BatteryLow, Check, CircleStop, HardDrive, Lock, Mic, MicOff, Pause, Pencil, Phone, Play, RotateCw, Trash2, Undo2, WifiOff } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { BackHeader, CodeBox, Header, Page } from '../chrome'
import { useT } from '../i18n'
import { api } from '../lib/api'
import { dropPages, getPages, putPages } from '../lib/pagestore'
import { useNav } from '../nav'
import { currentCode, CONSENT_VERSION, uid, useStore, type NoteSection, type Visit } from '../store'
import { Badge, Button, Card, cx, Field, Loading, Notice, Row, RowGroup, SectionHead, usePerson } from '../ui'
import { previewQuery } from '../lib/preview'
import { Waveform } from '../waveform'

const SECTION: Record<NoteSection['id'], [string, string]> = {
  reason: ['Why you went', 'سبب الزيارة'], said: ['What the doctor said', 'ما قاله الطبيب'], meds: ['Medicines mentioned', 'الأدوية المذكورة'],
  tests: ['Tests to do', 'التحاليل المطلوبة'], next: ['What happens next', 'الخطوة التالية'],
}
const READ_ALOUD = {
  en: 'I’d like to record this visit on my phone so I can remember what you tell me. Is that all right with everyone here?',
  ar: 'أودّ تسجيل هذه الزيارة على هاتفي حتى أتذكر ما تقوله لي. هل يوافق الجميع هنا على ذلك؟',
}
const CONSENT_LINE = { en: 'Everyone in the room agreed to this recording.', ar: 'وافق كل من في الغرفة على هذا التسجيل.' }
const mmss = (s: number) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

// ---------------------------------------------------------------- Visits tab
export function Visits() {
  const { tr, fmt, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const list = st.visits.filter((v) => v.person === p.id).sort((a, b) => b.date.localeCompare(a.date))
  const appts = st.appts.filter((a) => a.person === p.id).sort((a, b) => a.date.localeCompare(b.date))
  const badge = (v: Visit) => (v.status === 'check' ? <Badge>{tr('Needs your check', 'تحتاج مراجعتك')}</Badge> : v.status === 'preparing' ? <Badge tone="tint">{tr('Reading', 'جارٍ القراءة')}</Badge> : v.status === 'failed' ? <Badge tone="err">{tr('Try again', 'أعد المحاولة')}</Badge> : undefined)
  return (
    <>
      <Header />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Visits', 'الزيارات')}</h1>
        <Button variant="primary" icon={Mic} className="mt-4 w-full" onClick={() => nav.go({ name: 'consent' })}>{tr('Record a visit', 'تسجيل زيارة')}</Button>
        <SectionHead title={tr('Coming up', 'القادمة')} action={tr('Add', 'إضافة')} onAction={() => nav.go({ name: 'appt-edit' })} />
        {appts.length ? (
          <RowGroup>{appts.map((a) => <Row key={a.id} title={lx(a.doctor)} meta={`${fmt.weekday(a.date)}${a.time ? ' · ' + a.time : ''}`} sub={a.place} onClick={() => nav.go({ name: 'appts', id: a.id })} />)}</RowGroup>
        ) : <p className="text-body text-ink-2">{tr('No visits coming up.', 'لا توجد زيارات قادمة.')}</p>}
        <SectionHead title={tr('Past visits', 'الزيارات السابقة')} />
        {list.length ? (
          <RowGroup>{list.map((v) => <Row key={v.id} title={lx(v.doctor) || tr('Visit', 'زيارة')} meta={`${fmt.date(v.date)}${v.seconds ? ' · ' + tr(`${Math.round(v.seconds / 60)} min`, `${fmt.int(Math.round(v.seconds / 60))} دقيقة`) : ''}`} sub={v.typed ? tr('Typed notes', 'ملاحظات مكتوبة') : undefined} badge={badge(v)} onClick={() => nav.go({ name: 'visit', id: v.id })} />)}</RowGroup>
        ) : (
          <Card className="px-5 py-5"><p className="text-body">{tr('No visits yet. Record your next visit so you can remember what the doctor said.', 'لا توجد زيارات بعد. سجّل زيارتك القادمة لتتذكر ما قاله الطبيب.')}</p></Card>
        )}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- consent
export function Consent() {
  const { tr, lang, lx } = useT()
  const nav = useNav()
  const st = useStore()
  const { p, short } = usePerson()
  const next = st.appts.filter((a) => a.person === p.id).sort((a, b) => a.date.localeCompare(b.date))[0]
  const [doctor, setDoctor] = useState(next ? lx(next.doctor) : '')
  const start = () => {
    const id = uid()
    const consent = { text: `${CONSENT_LINE[lang]} ${READ_ALOUD[lang]}`, version: CONSENT_VERSION, at: new Date().toISOString(), lang }
    st.set((o) => ({ ...o, consents: [...o.consents, { id: uid(), key: 'recording', on: true, text: consent.text, version: CONSENT_VERSION, at: consent.at, person: p.id }],
      visits: [...o.visits, { id, person: p.id, doctor, date: new Date().toISOString().slice(0, 10), seconds: 0, consent, status: 'preparing', sections: [], audio: 'none' }] }))
    nav.replace({ name: 'recording', id })
  }
  return (
    <>
      <BackHeader label={tr('Record a visit', 'تسجيل زيارة')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Ask everyone first', 'اسأل الجميع أولًا')}</h1>
        <p className="mt-1 text-body text-ink-2">{tr(`Recording starts only after everyone in the room agrees. This is ${short}'s visit.`, `لا يبدأ التسجيل إلا بعد موافقة كل من في الغرفة. هذه زيارة ${short}.`)}</p>
        <Card className="mt-4 px-5 py-4">
          <p className="text-meta font-semibold text-ink-2">{tr('You can read this aloud', 'يمكنك قراءة هذا بصوت مسموع')}</p>
          <p lang="en" dir="ltr" className="mt-2 text-lead">{READ_ALOUD.en}</p>
          <p lang="ar" dir="rtl" className="mt-3 border-t border-line pt-3 font-ar text-lead">{READ_ALOUD.ar}</p>
        </Card>
        <Field label={tr('Who is the visit with? (optional)', 'مع من الزيارة؟ (اختياري)')} value={doctor} onChange={setDoctor} />
        <Button variant="primary" icon={Mic} className="mt-6 w-full" onClick={start}>{tr('Everyone agreed. Start recording', 'وافق الجميع. ابدأ التسجيل')}</Button>
        <Button className="mt-3 w-full" onClick={() => nav.replace({ name: 'typed', id: doctor })}>{tr('They said no. Type notes instead', 'لم يوافقوا. اكتب ملاحظات بدلًا من ذلك')}</Button>
        <p className="mt-4 text-meta text-ink-2">{tr('Medora saves what you agreed to, and when, with the visit.', 'يحفظ ميدورا ما وافقت عليه ووقته مع الزيارة.')}</p>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- typed notes (no recording)
export function Typed({ doctor: initial }: { doctor?: string }) {
  const { tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const [doctor, setDoctor] = useState(initial ?? '')
  const [said, setSaid] = useState('')
  const [next, setNext] = useState('')
  const save = () => {
    const id = uid()
    const sec = (sid: NoteSection['id'], text: string): NoteSection[] => (text.trim() ? [{ id: sid, check: 'ok', lines: text.split('\n').filter((x) => x.trim()).map((x) => ({ text: x.trim() })) }] : [])
    st.set((o) => ({ ...o, visits: [...o.visits, { id, person: p.id, doctor, date: new Date().toISOString().slice(0, 10), seconds: 0, typed: true, status: 'saved', audio: 'none', sections: [...sec('said', said), ...sec('next', next)] }] }))
    nav.replace({ name: 'visit', id })
    nav.showToast(tr('Notes saved', 'حُفظت الملاحظات'))
  }
  return (
    <>
      <BackHeader label={tr('Type notes', 'كتابة ملاحظات')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Type what the doctor said', 'اكتب ما قاله الطبيب')}</h1>
        <p className="mt-1 text-body text-ink-2">{tr('Nothing is recorded. Write it in your own words.', 'لا يُسجَّل شيء. اكتبه بكلماتك.')}</p>
        <Field label={tr('Who is the visit with? (optional)', 'مع من الزيارة؟ (اختياري)')} value={doctor} onChange={setDoctor} />
        <Field label={tr('What the doctor said', 'ما قاله الطبيب')} value={said} onChange={setSaid} multiline />
        <Field label={tr('What happens next', 'الخطوة التالية')} value={next} onChange={setNext} multiline />
        <Button variant="primary" className="mt-6 w-full" disabled={!said.trim() && !next.trim()} onClick={save}>{tr('Save the notes', 'حفظ الملاحظات')}</Button>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- recording
type RecState = 'ask' | 'denied' | 'none' | 'rec' | 'paused' | 'call'
export function Recording({ id }: { id: string }) {
  const { tr, fmt, lang } = useT()
  const nav = useNav()
  const st = useStore()
  const v = st.visits.find((x) => x.id === id)
  const finished = useRef(false)
  const stRef = useRef(st); stRef.current = st
  const preview = previewQuery.get('rec') as RecState | 'battery' | 'storage' | 'offline' | null
  const [state, setState] = useState<RecState>(preview && ['ask', 'denied', 'none', 'rec', 'paused', 'call'].includes(preview) ? (preview as RecState) : preview ? 'rec' : 'ask')
  const [secs, setSecs] = useState(preview ? 754 : 0)
  const [battery, setBattery] = useState(preview === 'battery')
  const [storage, setStorage] = useState(preview === 'storage')
  const [hidden, setHidden] = useState(false)
  const [confirmStop, setConfirmStop] = useState(false)
  const rec = useRef<MediaRecorder | null>(null)
  const chunks = useRef<Blob[]>([])
  const stream = useRef<MediaStream | null>(null)
  // For the sound line: the microphone's audio, read live (never played back or kept apart from the recording).
  const [live, setLive] = useState<{ ctx: AudioContext | null; stream: MediaStream } | null>(null)
  const audioCtx = useRef<AudioContext | null>(null)
  const wake = useRef<{ release: () => Promise<void> } | null>(null)
  useEffect(() => {
    if (state !== 'rec') return
    const t = setInterval(() => setSecs((s) => s + 1), 1000)
    return () => clearInterval(t)
  }, [state])
  const alive = useRef(true)
  useEffect(() => {
    alive.current = true
    const vis = () => { setHidden(document.hidden); if (document.hidden && rec.current?.state === 'recording') { rec.current.pause(); setState('paused') } }
    document.addEventListener('visibilitychange', vis)
    type Bat = { level: number; charging: boolean; addEventListener: (e: string, f: () => void) => void }
    const nb = navigator as Navigator & { getBattery?: () => Promise<Bat> }
    void nb.getBattery?.().then((b) => { const f = () => setBattery(b.level < 0.15 && !b.charging); f(); b.addEventListener('levelchange', f) })
    void navigator.storage?.estimate?.().then((e) => { if (e.quota && e.usage !== undefined && e.quota - e.usage < 50e6) setStorage(true) })
    return () => {
      document.removeEventListener('visibilitychange', vis); stream.current?.getTracks().forEach((t) => t.stop()); void wake.current?.release(); void audioCtx.current?.close().catch(() => undefined)
      // Left before finishing: the recording so far is kept as a visit to finish later; with nothing recorded, nothing is kept.
      alive.current = false
      setTimeout(() => { if (alive.current || finished.current) return; if (chunks.current.length) { rec.current?.stop(); stRef.current.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, status: 'failed', audio: 'kept' } : x)) })) } else stRef.current.set((o) => ({ ...o, visits: o.visits.filter((x) => x.id !== id || x.status !== 'preparing' || x.sections.length > 0) })) }, 0)
    }
  }, [])
  if (!v) return <><BackHeader label={tr('Back', 'رجوع')} /><Page><p className="text-body">{tr('This recording is no longer here.', 'لم يعد هذا التسجيل موجودًا.')}</p></Page></>
  const begin = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') return setState('none')
    // Made on the tap itself, so phones allow it to run; it only reads the sound level for the line.
    if (!audioCtx.current && typeof AudioContext !== 'undefined') { try { audioCtx.current = new AudioContext() } catch { audioCtx.current = null } }
    try {
      const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      stream.current = s
      setLive({ ctx: audioCtx.current, stream: s })
      s.getAudioTracks()[0]?.addEventListener('mute', () => { if (rec.current?.state === 'recording') { rec.current.pause(); setState('call') } })
      const r = new MediaRecorder(s)
      r.ondataavailable = (e) => { if (e.data.size) { chunks.current.push(e.data); void putPages('rec:' + id, { kind: 'audio', blob: new Blob(chunks.current, { type: r.mimeType }) }) } }
      r.start(1000) // a piece every second, kept on this phone as it records
      rec.current = r
      const wl = (navigator as Navigator & { wakeLock?: { request: (t: 'screen') => Promise<{ release: () => Promise<void> }> } }).wakeLock
      wake.current = (await wl?.request('screen').catch(() => null)) ?? null
      setState('rec')
    } catch (e) { setState((e as DOMException)?.name === 'NotAllowedError' ? 'denied' : 'none') }
  }
  const finish = async () => {
    finished.current = true
    const r = rec.current
    if (r && r.state !== 'inactive') { await new Promise<void>((ok) => { r.onstop = () => ok(); r.stop() }) }
    stream.current?.getTracks().forEach((t) => t.stop()); void wake.current?.release(); void audioCtx.current?.close().catch(() => undefined)
    st.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, seconds: secs, audio: chunks.current.length ? 'kept' : 'none' } : x)) }))
    void prepareNote(st, id, lang)
    nav.replace({ name: 'visit', id })
  }
  const toggle = () => {
    const r = rec.current
    if (state === 'rec') { r?.pause(); setState('paused') } else { r?.resume(); setState('rec') }
  }
  const offline = !st.online || preview === 'offline'
  return (
    <>
      <BackHeader label={tr('Recording', 'التسجيل')} />
      <Page>
        {state === 'ask' && (
          <Card className="px-5 py-6">
            <Mic aria-hidden size={32} />
            <h1 className="mt-3 text-h1 font-semibold">{tr('Medora needs the microphone', 'يحتاج ميدورا إلى الميكروفون')}</h1>
            <p className="mt-2 text-body">{tr('Only to record this visit. The recording stays on this phone until it is turned into a note. Your phone will ask you next.', 'لتسجيل هذه الزيارة فقط. يبقى التسجيل على هذا الهاتف حتى يتحول إلى ملاحظة. سيسألك هاتفك بعد ذلك.')}</p>
            <Button variant="primary" className="mt-6 w-full" onClick={() => void begin()}>{tr('Continue', 'متابعة')}</Button>
          </Card>
        )}
        {(state === 'denied' || state === 'none') && (
          <Card className="px-5 py-6">
            <MicOff aria-hidden size={32} className="text-err" />
            <h1 className="mt-3 text-h1 font-semibold">{state === 'denied' ? tr('The microphone is not allowed', 'الميكروفون غير مسموح به') : tr('This phone can’t record here', 'لا يمكن لهذا الهاتف التسجيل هنا')}</h1>
            <p className="mt-2 text-body">{state === 'denied' ? tr('Open your phone’s Settings, find your browser or Medora, and turn on the microphone. Then come back.', 'افتح إعدادات الهاتف، واختر المتصفح أو ميدورا، وفعّل الميكروفون، ثم عد.') : tr('This browser does not allow recording. You can type notes instead.', 'هذا المتصفح لا يسمح بالتسجيل. يمكنك كتابة الملاحظات بدلًا من ذلك.')}</p>
            <Button variant="primary" className="mt-6 w-full" onClick={() => { st.set((o) => ({ ...o, visits: o.visits.filter((x) => x.id !== id) })); nav.replace({ name: 'typed', id: typeof v.doctor === 'string' ? v.doctor : '' }) }}>{tr('Type notes instead', 'كتابة الملاحظات بدلًا من ذلك')}</Button>
            {state === 'denied' && <Button className="mt-3 w-full" onClick={() => void begin()}>{tr('Try again', 'أعد المحاولة')}</Button>}
          </Card>
        )}
        {(state === 'rec' || state === 'paused' || state === 'call') && (
          <>
            <h1 className="sr-only">{tr('Recording the visit', 'تسجيل الزيارة')}</h1>
            <div className="rounded-hero border border-hero-line bg-hero px-5 py-8 text-center text-white">
              <p role="status" className="inline-flex items-center gap-2 text-lead font-semibold">
                {state === 'rec' ? <span aria-hidden className="size-3 rounded-full bg-[#F28B82] motion-safe:animate-pulse" /> : <Pause aria-hidden size={20} />}
                {state === 'rec' ? tr('Recording', 'جارٍ التسجيل') : tr('Paused', 'متوقف مؤقتًا')}
              </p>
              <p className="num mt-3 text-value font-semibold" aria-label={tr(`${Math.floor(secs / 60)} minutes ${secs % 60} seconds`, `${fmt.int(Math.floor(secs / 60))} دقيقة و${fmt.int(secs % 60)} ثانية`)}><bdi dir="ltr">{mmss(secs)}</bdi></p>
              <Waveform ctx={live?.ctx ?? null} stream={live?.stream ?? null} active={state === 'rec'} className="mt-4" />
              <p className="mt-3 text-body text-white/85">{tr('Kept on this phone as it records', 'يُحفظ على هذا الهاتف أثناء التسجيل')}</p>
            </div>
            <div className="mt-4 space-y-3">
              {state === 'call' && <Notice tone="warn" icon={Phone} title={tr('Recording paused for a call', 'توقف التسجيل بسبب مكالمة')}>{tr('Tap Continue when the call ends. Nothing recorded so far is lost.', 'اضغط متابعة عند انتهاء المكالمة. لم يُفقد شيء مما سُجّل.')}</Notice>}
              {hidden && <Notice tone="warn" icon={Lock} title={tr('Recording paused', 'توقف التسجيل')}>{tr('The screen locked or you left Medora. Tap Continue.', 'قُفلت الشاشة أو غادرت ميدورا. اضغط متابعة.')}</Notice>}
              {battery && <Notice tone="warn" icon={BatteryLow} title={tr('The battery is low', 'البطارية منخفضة')}>{tr('Plug in the phone if you can. If it turns off, what was recorded so far is kept.', 'اشحن الهاتف إن أمكن. إذا انطفأ، يبقى ما سُجّل حتى الآن.')}</Notice>}
              {storage && <Notice tone="warn" icon={HardDrive} title={tr('The phone is almost full', 'ذاكرة الهاتف ممتلئة تقريبًا')}>{tr('Recording may stop soon. Finish the visit or free some space.', 'قد يتوقف التسجيل قريبًا. أنهِ الزيارة أو أفرغ بعض المساحة.')}</Notice>}
              {offline && <Notice icon={WifiOff} title={tr('No connection', 'لا يوجد اتصال')}>{tr('Recording goes on. The note is made when you are back online.', 'يستمر التسجيل. تُعدّ الملاحظة عند عودة الاتصال.')}</Notice>}
            </div>
            <Button variant="primary" icon={state === 'rec' ? Pause : Play} className="mt-6 w-full" onClick={toggle}>{state === 'rec' ? tr('Pause', 'إيقاف مؤقت') : tr('Continue', 'متابعة')}</Button>
            {!confirmStop ? <Button icon={CircleStop} className="mt-3 w-full" onClick={() => setConfirmStop(true)}>{tr('Finish visit', 'إنهاء الزيارة')}</Button> : (
              <Card className="mt-3 px-4 py-4">
                <p className="text-body font-semibold">{tr('Finish the recording?', 'إنهاء التسجيل؟')}</p>
                <div className="mt-3 flex flex-wrap gap-2"><Button className="flex-1" onClick={() => void finish()}>{tr('Yes, finish', 'نعم، إنهاء')}</Button><Button className="flex-1" onClick={() => setConfirmStop(false)}>{tr('Keep recording', 'متابعة التسجيل')}</Button></div>
              </Card>
            )}
            <p className="mt-4 text-meta text-ink-2">{tr('Keep Medora open with the screen on. On iPhone, recording stops if the screen locks or you switch apps.', 'أبقِ ميدورا مفتوحًا والشاشة مضاءة. على iPhone، يتوقف التسجيل إذا قُفلت الشاشة أو انتقلت إلى تطبيق آخر.')}</p>
          </>
        )}
      </Page>
    </>
  )
}

type Scribe = { chief_complaint?: string | null; preliminary_assessment?: string | null; medications?: { name: string; dosage?: string | null; frequency?: string | null; context?: string }[]
  ordered_tests?: { name: string }[]; lifestyle_and_followup?: { text: string }[]; explanations?: { patient_summary?: string | null }; transcript?: { segments: { text: string; start?: number | null }[] } | null }

/** Turns the recording into a draft note (needs the service, AI consent and a connection). */
/** `allowed`: the person has just tapped "Allow and make the note" (the consent is saved, but `st` is not updated yet). */
export async function prepareNote(st: ReturnType<typeof useStore>, id: string, lang: 'en' | 'ar' = 'en', allowed = false) {
  const patch = (p: Partial<Visit>) => st.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, ...p } : x)) }))
  patch({ status: 'preparing', why: undefined })
  const audio = await getPages('rec:' + id)
  const ai = allowed || st.consentOn('ai'), abroad = allowed || st.consentOn('abroad')
  // Each reason gets its own message and fix on the visit screen; nothing is sent unless all are met.
  if (!audio || audio.kind !== 'audio') return patch({ status: 'failed', why: 'audio' })
  if (!currentCode()) return patch({ status: 'failed', why: 'code' })
  if (!st.online) return patch({ status: 'failed', why: 'offline' })
  if (!ai || !abroad) return patch({ status: 'failed', why: 'consent' })
  const fd = new FormData()
  // The consent screen came first (its text, version and time are saved with the visit), so everyone agreed.
  fd.append('file', audio.blob, 'visit.webm'); fd.append('consent_confirmed', 'true'); fd.append('language_hint', 'auto'); fd.append('summary_language', lang)
  const r = await api<Scribe>('/demo/scribe', { code: currentCode(), form: fd, consent: { store: st.consentOn('storage'), ai: true, abroad } })
  if (!r.ok) return patch({ status: 'failed', why: r.error.kind === 'net' ? 'offline' : r.error.kind === 'code' ? 'code' : r.error.code === 'ai_consent_required' ? 'consent' : r.error.kind === 'busy' || r.error.kind === 'slow' ? 'busy' : 'server' })
  const x = r.data
  const sec = (sid: NoteSection['id'], lines: (string | null | undefined)[]): NoteSection[] => { const l = lines.filter((s): s is string => Boolean(s?.trim())); return l.length ? [{ id: sid, check: 'pending', lines: l.map((text) => ({ text })) }] : [] }
  patch({ status: 'check', sections: [
    ...sec('reason', [x.chief_complaint]), ...sec('said', [x.explanations?.patient_summary ?? x.preliminary_assessment]),
    ...sec('meds', (x.medications ?? []).map((m) => [m.name, m.dosage, m.frequency].filter(Boolean).join(' '))),
    ...sec('tests', (x.ordered_tests ?? []).map((t) => t.name)), ...sec('next', (x.lifestyle_and_followup ?? []).map((f) => f.text)),
  ] })
  st.notify({ en: 'A visit note is ready to check', ar: 'ملاحظة زيارة جاهزة للمراجعة' }, { en: 'Open Medora to check it.', ar: 'افتح ميدورا لمراجعتها.' }, 'visit:' + id)
}

// ---------------------------------------------------------------- visit note: check, save, audio
export function VisitDetail({ id }: { id: string }) {
  const { tr, fmt, lx, lang } = useT()
  const nav = useNav()
  const st = useStore()
  const v = st.visits.find((x) => x.id === id)
  const [edit, setEdit] = useState<string | null>(null)
  const [text, setText] = useState('')
  const [audioUrl, setAudioUrl] = useState<string | null>(null)
  const [askAudio, setAskAudio] = useState(false)
  const [confirmDel, setConfirmDel] = useState(false)
  const player = useRef<HTMLAudioElement>(null)
  useEffect(() => { if (v?.audio === 'kept') void getPages('rec:' + id).then((p) => { if (p?.kind === 'audio') setAudioUrl(URL.createObjectURL(p.blob)) }) }, [id, v?.audio])
  if (!v) return <><BackHeader label={tr('Back', 'رجوع')} /><Page><p className="text-body">{tr('This visit is no longer here.', 'لم تعد هذه الزيارة موجودة.')}</p></Page></>
  const setSec = (sid: string, p: Partial<NoteSection>) => st.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, sections: x.sections.map((s) => (s.id === sid ? { ...s, ...p } : s)) } : x)) }))
  const left = v.sections.filter((s) => s.check === 'pending').length
  const play = (t?: number) => { const a = player.current; if (!a || t === undefined) return; a.currentTime = t; void a.play() }
  const save = () => { st.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, status: 'saved' } : x)) })); if (v.audio === 'kept') setAskAudio(true); nav.showToast(tr('Visit note saved', 'حُفظت ملاحظة الزيارة')) }
  const remove = () => { st.set((o) => ({ ...o, visits: o.visits.filter((x) => x.id !== id) })); void dropPages('rec:' + id); nav.back(); nav.showToast(tr('Visit deleted', 'حُذفت الزيارة')) }
  return (
    <>
      <BackHeader label={tr('Visit', 'الزيارة')} />
      <Page>
        <p className="text-meta text-ink-2">{fmt.date(v.date)}{v.seconds ? ` · ${v.seconds < 60 ? tr('under 1 min', 'أقل من دقيقة') : tr(`${Math.round(v.seconds / 60)} min`, `${fmt.int(Math.round(v.seconds / 60))} دقيقة`)}` : ''}</p>
        <h1 className="text-h1 font-semibold">{lx(v.doctor) || tr('Visit', 'زيارة')}</h1>
        {v.status === 'preparing' && <div className="mt-4"><Loading text={tr('Making the note. This can take a few minutes. You can leave this screen.', 'جارٍ إعداد الملاحظة. قد يستغرق ذلك بضع دقائق. يمكنك مغادرة هذه الشاشة.')} /></div>}
        {v.status === 'failed' && (() => {
          // An old visit has no reason saved: work it out from what is missing now.
          const why = v.why ?? (!st.code ? 'code' : !st.online ? 'offline' : !st.consentOn('ai') || !st.consentOn('abroad') ? 'consent' : 'server')
          const msg = {
            code: [tr("The note couldn't be made", 'تعذّر إعداد الملاحظة'), tr('Enter the test access code to make the note. The recording is kept on this phone.', 'أدخل رمز التجربة لإعداد الملاحظة. التسجيل محفوظ على هذا الهاتف.')],
            offline: [tr('No connection', 'لا يوجد اتصال'), tr('The recording is kept on this phone. Try again when you are online.', 'التسجيل محفوظ على هذا الهاتف. أعد المحاولة عند عودة الاتصال.')],
            consent: [tr('Making the note needs your permission', 'إعداد الملاحظة يحتاج إلى إذنك'), tr('Medora’s AI service turns the recording into a note on servers outside your region. It does this only if you allow it. You can change it at any time in Settings › Privacy.', 'تحوّل خدمة الذكاء الاصطناعي في ميدورا التسجيل إلى ملاحظة على خوادم خارج منطقتك، ولا تفعل ذلك إلا بإذنك. يمكنك تغيير ذلك في أي وقت من الإعدادات › الخصوصية.')],
            audio: [tr('The recording is not on this phone', 'التسجيل غير موجود على هذا الهاتف'), tr('Without it the note can’t be made. You can type notes instead.', 'لا يمكن إعداد الملاحظة بدونه. يمكنك كتابة الملاحظات بدلًا من ذلك.')],
            busy: [tr('The AI service is busy', 'خدمة الذكاء الاصطناعي مشغولة'), tr('It may be busy, or today’s free test limit may be used up. The recording is kept on this phone. Try again later.', 'قد تكون مشغولة، أو قد يكون حد التجربة المجاني لهذا اليوم قد انتهى. التسجيل محفوظ على هذا الهاتف. أعد المحاولة لاحقًا.')],
            server: [tr("The note couldn't be made", 'تعذّر إعداد الملاحظة'), tr('Something went wrong on Medora’s side. The recording is kept on this phone. Try again.', 'حدث خطأ من جهة ميدورا. التسجيل محفوظ على هذا الهاتف. أعد المحاولة.')],
          }[why]
          const allow = () => { st.setConsent('ai', true, lang); st.setConsent('abroad', true, lang); void prepareNote(st, id, lang, true) }
          return (
          <div className="mt-4">
            <Notice tone={why === 'consent' ? 'warn' : 'err'} icon={RotateCw} title={msg[0]}>{msg[1]}</Notice>
            {why === 'code' ? <CodeBox className="mt-3" onSaved={() => void prepareNote(st, id, lang)} />
              : why === 'consent' ? <Button variant="primary" className="mt-3 w-full" onClick={allow}>{tr('Allow and make the note', 'السماح وإعداد الملاحظة')}</Button>
              : why !== 'audio' && <Button variant="primary" className="mt-3 w-full" onClick={() => void prepareNote(st, id, lang)}>{tr('Try again', 'أعد المحاولة')}</Button>}
            <Button className="mt-3 w-full" onClick={() => nav.replace({ name: 'typed', id: lx(v.doctor) })}>{tr('Type notes instead', 'كتابة الملاحظات بدلًا من ذلك')}</Button>
          </div>
          )
        })()}
        {v.status === 'check' && <div className="mt-4"><Notice tone="warn" title={tr('Check each part against what you remember', 'راجع كل جزء بحسب ما تتذكره')}>{tr('Medora wrote this from the recording and may have misheard. Nothing joins the record until you save.', 'كتب ميدورا هذا من التسجيل وقد يخطئ في السمع. لا يُضاف شيء إلى السجل قبل الحفظ.')}</Notice></div>}
        {audioUrl && <audio ref={player} src={audioUrl} controls className="mt-4 w-full" aria-label={tr('Visit recording', 'تسجيل الزيارة')} />}
        {v.sections.map((s) => (
          <section key={s.id} aria-labelledby={'s-' + s.id} className="mt-5">
            <h2 id={'s-' + s.id} className="text-h2 font-semibold">{tr(...SECTION[s.id])}</h2>
            <Card className="mt-2 px-4 py-3">
              {edit === s.id ? (
                <>
                  <Field label={tr('Write it as you remember it', 'اكتبه كما تتذكره')} value={text} onChange={setText} multiline />
                  <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => { setSec(s.id, { check: 'fixed', lines: text.split('\n').filter((x) => x.trim()).map((x) => ({ text: x.trim() })) }); setEdit(null) }}>{tr('Save the fix', 'حفظ التصحيح')}</Button><Button className="flex-1" onClick={() => setEdit(null)}>{tr('Cancel', 'إلغاء')}</Button></div>
                </>
              ) : (
                <>
                  <ul className="space-y-2">{s.lines.map((ln, i) => (
                    <li key={i} className="flex items-start gap-2">
                      <p className="min-w-0 flex-1 text-body">{lx(ln.text)}</p>
                      {audioUrl && ln.t !== undefined && <button type="button" onClick={() => play(ln.t)} aria-label={tr(`Play from ${mmss(ln.t)}`, `تشغيل من ${mmss(ln.t)}`)} className="grid size-12 shrink-0 place-items-center rounded-full border border-field"><Play aria-hidden size={18} /></button>}
                      {!audioUrl && ln.t !== undefined && <span className="num shrink-0 pt-0.5 text-meta text-ink-2"><bdi dir="ltr">{mmss(ln.t)}</bdi></span>}
                    </li>
                  ))}</ul>
                  {v.status === 'check' && (
                    <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-line pt-3">
                      {s.check === 'pending' ? (
                        <><Button icon={Check} onClick={() => setSec(s.id, { check: 'ok' })}>{tr('Looks right', 'صحيح')}</Button><Button icon={Pencil} onClick={() => { setEdit(s.id); setText(s.lines.map((x) => lx(x.text)).join('\n')) }}>{tr('Fix', 'تصحيح')}</Button></>
                      ) : (
                        <><span className="inline-flex items-center gap-1.5 text-body font-semibold"><Check aria-hidden size={18} />{s.check === 'ok' ? tr('Looks right', 'صحيح') : tr('Fixed', 'صُحّح')}</span><Button variant="quiet" icon={Undo2} onClick={() => setSec(s.id, { check: 'pending' })}>{tr('Change', 'تغيير')}</Button></>
                      )}
                    </div>
                  )}
                </>
              )}
            </Card>
          </section>
        ))}
        {v.status === 'check' && (
          <div className="mt-6">
            <Button variant="primary" className="w-full" disabled={left > 0} onClick={save}>{tr('Save the visit note', 'حفظ ملاحظة الزيارة')}</Button>
            {left > 0 && <p className="mt-2 text-center text-meta font-semibold">{left === 1 ? tr('1 part left to check', 'بقي جزء واحد للمراجعة') : tr(`${left} parts left to check`, `بقي ${fmt.int(left)} أجزاء للمراجعة`)}</p>}
          </div>
        )}
        {v.status === 'saved' && !v.typed && <p className="mt-5 text-meta text-ink-2">{tr('Written by Medora from the recording and checked by you.', 'كتبه ميدورا من التسجيل وراجعته أنت.')}</p>}
        {askAudio && (
          <Card className="mt-5 px-4 py-4">
            <p className="text-body font-semibold">{tr('Keep the recording?', 'هل تحتفظ بالتسجيل؟')}</p>
            <p className="text-meta text-ink-2">{tr('It is kept only on this phone. The note stays either way.', 'يُحفظ على هذا الهاتف فقط. تبقى الملاحظة في الحالتين.')}</p>
            <div className="mt-3 flex flex-wrap gap-2">
              <Button className="flex-1" onClick={() => setAskAudio(false)}>{tr('Keep it', 'الاحتفاظ به')}</Button>
              <Button className="flex-1" icon={Trash2} onClick={() => { void dropPages('rec:' + id); setAudioUrl(null); st.set((o) => ({ ...o, visits: o.visits.map((x) => (x.id === id ? { ...x, audio: 'deleted' } : x)) })); setAskAudio(false) }}>{tr('Delete it', 'حذفه')}</Button>
            </div>
          </Card>
        )}
        {v.status === 'saved' && v.audio === 'kept' && !askAudio && <Button variant="quiet" icon={Trash2} className="mt-4" onClick={() => setAskAudio(true)}>{tr('Delete the recording', 'حذف التسجيل')}</Button>}
        {v.consent && <p className="mt-4 text-meta text-ink-2">{tr('Agreed before recording', 'تمت الموافقة قبل التسجيل')}: {fmt.date(v.consent.at.slice(0, 10))}, <bdi dir="ltr">{v.consent.at.slice(11, 16)}</bdi></p>}
        <div className={cx('mt-6 border-t border-line pt-4')}>
          {!confirmDel ? <Button variant="quiet" icon={Trash2} onClick={() => setConfirmDel(true)}>{tr('Delete this visit', 'حذف هذه الزيارة')}</Button> : (
            <Notice tone="err" title={tr('Delete this visit and its recording?', 'حذف هذه الزيارة وتسجيلها؟')}>
              <div className="mt-2 flex flex-wrap gap-2"><Button className="flex-1" onClick={remove}>{tr('Delete', 'حذف')}</Button><Button className="flex-1" onClick={() => setConfirmDel(false)}>{tr('Cancel', 'إلغاء')}</Button></div>
            </Notice>
          )}
        </div>
        {v.status === 'saved' && <Button className="mt-4 w-full" onClick={() => nav.go({ name: 'brief-new', from: 'visit:' + id })}>{tr('Prepare a 1-page summary', 'إعداد ملخص من صفحة واحدة')}</Button>}
      </Page>
    </>
  )
}
