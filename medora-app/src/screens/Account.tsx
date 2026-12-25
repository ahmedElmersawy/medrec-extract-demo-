// Stage 6: the first screens, sign-in, lock, family, settings, privacy, notifications and help.
// The test build has no message service: the sign-in code is shown on screen and says so.
import { Bell, ChevronRight, Download, Fingerprint, Globe, HelpCircle, KeyRound, LogOut, Shield, Trash2, Type, UserPlus, Users } from 'lucide-react'
import { useEffect, useState } from 'react'
import { relationText, BackHeader, Page } from '../chrome'
import { TODAY } from '../data'
import { useSettings, useT, type TextSize, type Theme } from '../i18n'
import { useNav } from '../nav'
import { CONSENT_TEXT, CONSENT_VERSION, uid, useStore, type Person, type Region } from '../store'
import { Avatar, Button, Card, Choice, cx, Field, Notice, Row, RowGroup, SectionHead, Switch, Tick } from '../ui'
import { previewQuery } from '../lib/preview'

const TEST_CODE = '246810'
const age = (born?: string) => (born ? Math.floor((Date.parse(TODAY) - Date.parse(born)) / 3.15576e10) : null)

// ---------------------------------------------------------------- first run
function Shell({ children, step }: { children: React.ReactNode; step?: [number, number] }) {
  const { tr } = useT()
  return (
    <main className="mx-auto flex min-h-dvh max-w-[480px] flex-col px-5 pb-8 pt-[max(24px,var(--sat))]">
      {step && <p className="mb-4 text-meta text-ink-2">{tr(`Step ${step[0]} of ${step[1]}`, `الخطوة ${step[0]} من ${step[1]}`)}</p>}
      {children}
    </main>
  )
}

export function FirstRun() {
  const st = useStore()
  const stage = st.account.stage
  if (stage === 'welcome') return <Welcome />
  if (stage === 'onboarding') return <Onboarding />
  if (stage === 'signin') return <SignIn />
  if (stage === 'code') return <CodeEntry />
  if (stage === 'setup') return <Setup />
  if (stage === 'privacy') return <PrivacyFirst />
  return <SecuritySetup />
}
const go = (st: ReturnType<typeof useStore>, stage: ReturnType<typeof useStore>['account']['stage'], more: Partial<ReturnType<typeof useStore>['account']> = {}) => st.set((o) => ({ ...o, account: { ...o.account, ...more, stage } }))

function Welcome() {
  const { tr } = useT()
  const { s, set } = useSettings()
  const st = useStore()
  return (
    <Shell>
      <div className="flex justify-end"><button type="button" onClick={() => set({ lang: s.lang === 'ar' ? 'en' : 'ar' })} className="inline-flex min-h-12 items-center gap-2 rounded-full border border-field px-4 text-body font-semibold"><Globe aria-hidden size={18} />{s.lang === 'ar' ? 'English' : 'العربية'}</button></div>
      <div className="flex flex-1 flex-col justify-center">
        <p className="text-h2 font-semibold text-mark">Medora</p>
        <h1 className="mt-2 text-[2rem] font-semibold leading-tight">{tr('Your family’s health papers, in one place', 'أوراق عائلتك الصحية في مكان واحد')}</h1>
        <p className="mt-3 text-lead text-ink-2">{tr('Add lab results and prescriptions, record what the doctor says, and take a 1-page summary to your next visit.', 'أضف نتائج التحاليل والوصفات، وسجّل ما يقوله الطبيب، وخذ ملخصًا من صفحة واحدة إلى زيارتك القادمة.')}</p>
      </div>
      <Button variant="primary" className="w-full" onClick={() => go(st, 'onboarding')}>{tr('Get started', 'ابدأ')}</Button>
      <Button className="mt-3 w-full" onClick={() => go(st, 'signin')}>{tr('I already have an account', 'لدي حساب بالفعل')}</Button>
      <button type="button" onClick={() => { st.loadSample(); go(st, 'ready') }} className="mt-3 min-h-12 text-body font-semibold underline underline-offset-4">{tr('Look around with a sample record', 'تجوّل بسجل تجريبي')}</button>
    </Shell>
  )
}

const STEPS: [string, string, string, string][] = [
  ['Add any paper', 'Take a picture, choose a PDF, or paste a link. You check what Medora read before it is saved.', 'أضف أي ورقة', 'صوّر الورقة أو اختر ملف PDF أو الصق رابطًا. تراجع ما قرأه ميدورا قبل حفظه.'],
  ['Remember the visit', 'With everyone’s agreement, record the visit and get a note you check line by line.', 'تذكّر الزيارة', 'بموافقة الجميع، سجّل الزيارة واحصل على ملاحظة تراجعها سطرًا سطرًا.'],
  ['For the whole family', 'Keep a record for a child or a parent, with their agreement, and switch in one tap.', 'للعائلة كلها', 'احتفظ بسجل لطفل أو لأحد الوالدين، بموافقته، وانتقل بينها بلمسة واحدة.'],
]
function Onboarding() {
  const { tr } = useT()
  const st = useStore()
  const [i, setI] = useState(0)
  const s = STEPS[i]
  return (
    <Shell>
      <div className="flex justify-end"><button type="button" onClick={() => go(st, 'signin')} className="min-h-12 min-w-12 px-2 text-body font-semibold underline underline-offset-4">{tr('Skip', 'تخطٍّ')}</button></div>
      <div className="flex flex-1 flex-col justify-center" aria-live="polite">
        <h1 className="text-h1 font-semibold">{tr(s[0], s[2])}</h1>
        <p className="mt-3 text-lead">{tr(s[1], s[3])}</p>
      </div>
      <div className="mb-6 flex justify-center gap-2" role="img" aria-label={tr(`Page ${i + 1} of 3`, `الصفحة ${i + 1} من 3`)}>
        {STEPS.map((_, k) => <span key={k} className={cx('h-2.5 rounded-full', k === i ? 'w-8 bg-accent' : 'w-2.5 bg-field')} />)}
      </div>
      <Button variant="primary" className="w-full" onClick={() => (i < 2 ? setI(i + 1) : go(st, 'signin'))}>{i < 2 ? tr('Next', 'التالي') : tr('Create my account', 'إنشاء حسابي')}</Button>
      {i > 0 && <Button className="mt-3 w-full" onClick={() => setI(i - 1)}>{tr('Back', 'رجوع')}</Button>}
    </Shell>
  )
}

function SignIn() {
  const { tr } = useT()
  const st = useStore()
  const [method, setMethod] = useState<'email' | 'phone'>(st.account.method ?? 'email')
  const [v, setV] = useState(st.account.contact ?? '')
  const ok = method === 'email' ? /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()) : /^\+?[\d\s-]{8,}$/.test(v.trim())
  return (
    <Shell>
      <h1 className="text-h1 font-semibold">{st.account.expired ? tr('Please sign in again', 'يُرجى تسجيل الدخول مجددًا') : tr('Sign in or create an account', 'سجّل الدخول أو أنشئ حسابًا')}</h1>
      {st.account.expired && <div className="mt-3"><Notice>{tr('You were signed out to keep the record safe. Nothing was lost.', 'سُجّل خروجك للحفاظ على أمان السجل. لم يُفقد شيء.')}</Notice></div>}
      <p className="mt-2 text-body text-ink-2">{tr('We send you a code. There is no password to remember.', 'نرسل لك رمزًا. لا توجد كلمة مرور لتتذكرها.')}</p>
      <Choice label={tr('Send the code by', 'أرسل الرمز عبر')} value={method} onChange={(m) => { setMethod(m); setV('') }} options={[['email', tr('Email', 'البريد الإلكتروني')], ['phone', tr('Text message', 'رسالة نصية')]]} />
      <Field label={method === 'email' ? tr('Email address', 'البريد الإلكتروني') : tr('Mobile number', 'رقم الجوال')} value={v} onChange={setV} type={method === 'email' ? 'email' : 'tel'} inputMode={method === 'email' ? 'email' : 'tel'} autoComplete={method === 'email' ? 'email' : 'tel'} dir="ltr" />
      <Button variant="primary" className="mt-6 w-full" disabled={!ok} onClick={() => go(st, 'code', { contact: v.trim(), method, expired: false })}>{tr('Send the code', 'إرسال الرمز')}</Button>
    </Shell>
  )
}

function CodeEntry() {
  const { tr, fmt } = useT()
  const st = useStore()
  const [code, setCode] = useState('')
  const [err, setErr] = useState<'wrong' | 'expired' | null>(previewQuery.get('otp') === 'expired' ? 'expired' : null)
  const [wait, setWait] = useState(30)
  const [sentAt, setSentAt] = useState(Date.now())
  useEffect(() => { if (wait <= 0) return; const t = setTimeout(() => setWait(wait - 1), 1000); return () => clearTimeout(t) }, [wait])
  const check = (c: string) => {
    if (c.length < 6) return
    if (Date.now() - sentAt > 10 * 60_000) return setErr('expired')
    if (c !== TEST_CODE) return setErr('wrong')
    const returning = st.people.some((p) => p.relation === 'self' && p.name.en !== 'Me') || st.account.sample
    go(st, returning ? 'ready' : 'setup')
  }
  return (
    <Shell>
      <h1 className="text-h1 font-semibold">{tr('Enter the code', 'أدخل الرمز')}</h1>
      <p className="mt-2 text-body">{tr('We sent a 6-digit code to', 'أرسلنا رمزًا من 6 أرقام إلى')} <bdi dir="ltr" className="font-semibold">{st.account.contact}</bdi></p>
      <button type="button" onClick={() => go(st, 'signin')} className="min-h-12 text-start text-body font-semibold underline underline-offset-4">{st.account.method === 'phone' ? tr('Change the number', 'تغيير الرقم') : tr('Change the email', 'تغيير البريد')}</button>
      <div className="mt-2"><Notice>{tr(`This test build sends no messages. The code is ${TEST_CODE}.`, `نسخة التجربة هذه لا ترسل رسائل. الرمز هو ${TEST_CODE}.`)}</Notice></div>
      <Field label={tr('Code', 'الرمز')} value={code} onChange={(v) => { const c = v.replace(/[٠-٩]/g, (d) => String(d.charCodeAt(0) - 0x660)).replace(/\D/g, '').slice(0, 6); setCode(c); setErr(null); check(c) }} inputMode="numeric" autoComplete="one-time-code" dir="ltr"
        error={err === 'wrong' ? tr('That code is not right. Check it and try again.', 'هذا الرمز غير صحيح. تحقق منه وأعد المحاولة.') : err === 'expired' ? tr('This code has expired. Ask for a new one.', 'انتهت صلاحية هذا الرمز. اطلب رمزًا جديدًا.') : undefined} />
      <Button variant="primary" className="mt-6 w-full" disabled={code.length < 6} onClick={() => check(code)}>{tr('Continue', 'متابعة')}</Button>
      <Button className="mt-3 w-full" disabled={wait > 0 && err !== 'expired'} onClick={() => { setWait(30); setSentAt(Date.now()); setErr(null); setCode('') }}>{wait > 0 && err !== 'expired' ? tr(`Send a new code in ${wait} s`, `إرسال رمز جديد بعد ${fmt.int(wait)} ث`) : tr('Send a new code', 'إرسال رمز جديد')}</Button>
    </Shell>
  )
}

function TextSizePick() {
  const { tr } = useT()
  const { s, set } = useSettings()
  return (
    <>
      <Choice<TextSize> label={tr('Text size', 'حجم النص')} value={s.textSize} onChange={(v) => set({ textSize: v })} options={[['default', tr('Standard', 'عادي')], ['large', tr('Large', 'كبير')], ['larger', tr('Larger', 'أكبر')], ['largest', tr('Largest', 'الأكبر')]]} />
      <Card className="mt-3 px-4 py-3" ><p className="text-meta text-ink-2">{tr('Preview', 'معاينة')}</p><p className="text-body">{tr('HbA1c 5.9 % on 14 December 2026', '⁦HbA1c 5.9 %⁩ في 14 ديسمبر 2026')}</p></Card>
      <Card className="mt-3"><Switch label={tr('Bold text', 'نص عريض')} on={s.bold} onChange={(v) => set({ bold: v })} /></Card>
      <Choice<Theme> label={tr('Appearance', 'المظهر')} value={s.theme} onChange={(v) => set({ theme: v })} options={[
        ['system', tr('Match this phone', 'مثل إعداد الهاتف'), tr('Light or dark, as the phone is set', 'فاتح أو داكن حسب إعداد الهاتف')],
        ['light', tr('Light', 'فاتح')], ['dark', tr('Dark', 'داكن')]]} />
    </>
  )
}

function Setup() {
  const { tr } = useT()
  const st = useStore()
  const [name, setName] = useState('')
  const [born, setBorn] = useState('')
  const [region, setRegion] = useState<Region>(st.account.region)
  const save = () => st.set((o) => ({ ...o, account: { ...o.account, stage: 'privacy', region, selfName: { en: name.trim(), ar: name.trim() }, selfBorn: born || undefined },
    people: o.people.map((p) => (p.relation === 'self' ? { ...p, name: { en: name.trim(), ar: name.trim() }, short: { en: name.trim().split(/\s+/)[0], ar: name.trim().split(/\s+/)[0] }, born: born || undefined } : p)) }))
  return (
    <Shell step={[1, 3]}>
      <h1 className="text-h1 font-semibold">{tr('About you', 'عنك')}</h1>
      <Field label={tr('Your name', 'اسمك')} value={name} onChange={setName} autoComplete="name" dir="auto" />
      <Field label={tr('Date of birth (optional)', 'تاريخ الميلاد (اختياري)')} type="date" value={born} onChange={setBorn} dir="ltr" hint={tr('Shown on the summary you give a doctor.', 'يظهر في الملخص الذي تعطيه للطبيب.')} />
      <Choice<Region> label={tr('Where do you live?', 'أين تعيش؟')} value={region} onChange={setRegion} options={[['sa', tr('Saudi Arabia', 'السعودية'), tr('Emergency number 997', 'رقم الطوارئ 997')], ['us', tr('United States', 'الولايات المتحدة'), tr('Emergency number 911', 'رقم الطوارئ 911')]]} />
      <TextSizePick />
      <Button variant="primary" className="mt-6 w-full" disabled={!name.trim()} onClick={save}>{tr('Continue', 'متابعة')}</Button>
    </Shell>
  )
}

function Consents({ first }: { first?: boolean }) {
  const { tr, lang, l } = useT()
  const st = useStore()
  const rows: ['storage' | 'ai' | 'abroad', string, string][] = [
    ['storage', 'Keep my documents in my account', 'احفظ مستنداتي في حسابي'],
    ['ai', 'Let AI read my documents and answer questions', 'اسمح للذكاء الاصطناعي بقراءة مستنداتي والإجابة عن الأسئلة'],
    ['abroad', 'Allow processing outside my region', 'السماح بالمعالجة خارج منطقتي'],
  ]
  return (
    <Card className="divide-y divide-line">
      {rows.map(([k, en, ar]) => <Switch key={k} label={tr(en, ar)} sub={l(CONSENT_TEXT[k])} on={st.consentOn(k)} onChange={(v) => st.setConsent(k, v, lang)} />)}
      {first && <p className="px-4 py-3 text-meta text-ink-2">{tr('Each choice is saved with its wording and the time. You can change it at any time in Settings.', 'يُحفظ كل اختيار مع نصه ووقته. يمكنك تغييره في أي وقت من الإعدادات.')}</p>}
    </Card>
  )
}

function PrivacyFirst() {
  const { tr } = useT()
  const st = useStore()
  return (
    <Shell step={[2, 3]}>
      <h1 className="text-h1 font-semibold">{tr('Your choices', 'اختياراتك')}</h1>
      <p className="mt-2 text-body">{tr('All of these are off. Turn on only what you want. Medora works without AI, but it can’t read documents for you.', 'كل هذه الخيارات متوقفة. فعّل ما تريده فقط. يعمل ميدورا دون ذكاء اصطناعي، لكنه لا يستطيع قراءة المستندات عنك.')}</p>
      <div className="mt-4"><Consents first /></div>
      <Button variant="primary" className="mt-6 w-full" onClick={() => go(st, 'security')}>{tr('Continue', 'متابعة')}</Button>
    </Shell>
  )
}

function PinPad({ title, onDone, error }: { title: string; onDone: (pin: string) => void; error?: string }) {
  const { tr } = useT()
  const [pin, setPin] = useState('')
  return (
    <>
      <h1 className="text-h1 font-semibold">{title}</h1>
      <Field label={tr('4 to 6 digits', 'من 4 إلى 6 أرقام')} value={pin} onChange={(v) => setPin(v.replace(/\D/g, '').slice(0, 6))} type="password" inputMode="numeric" autoComplete="off" dir="ltr" error={error} />
      <Button variant="primary" className="mt-6 w-full" disabled={pin.length < 4} onClick={() => { onDone(pin); setPin('') }}>{tr('Continue', 'متابعة')}</Button>
    </>
  )
}

const hashPin = async (pin: string) => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode('medora:' + pin))), (b) => b.toString(16).padStart(2, '0')).join('')
const bioAvailable = async () => Boolean(window.PublicKeyCredential && (await PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable().catch(() => false)))
async function bioRegister(): Promise<string | null> {
  try {
    const c = (await navigator.credentials.create({ publicKey: { challenge: crypto.getRandomValues(new Uint8Array(32)), rp: { name: 'Medora' }, user: { id: crypto.getRandomValues(new Uint8Array(16)), name: 'medora', displayName: 'Medora' }, pubKeyCredParams: [{ type: 'public-key', alg: -7 }, { type: 'public-key', alg: -257 }], authenticatorSelection: { authenticatorAttachment: 'platform', userVerification: 'required' }, timeout: 60000 } })) as PublicKeyCredential | null
    return c ? btoa(String.fromCharCode(...new Uint8Array(c.rawId))) : null
  } catch { return null }
}
async function bioCheck(id: string) {
  try { return Boolean(await navigator.credentials.get({ publicKey: { challenge: crypto.getRandomValues(new Uint8Array(32)), allowCredentials: [{ type: 'public-key', id: Uint8Array.from(atob(id), (c) => c.charCodeAt(0)) }], userVerification: 'required', timeout: 60000 } })) } catch { return false }
}
const BIO_KEY = 'medora.v8.bio'

function SecuritySetup() {
  const { tr } = useT()
  const st = useStore()
  const [step, setStep] = useState<'pin' | 'again' | 'bio'>('pin')
  const [first, setFirst] = useState('')
  const [err, setErr] = useState<string>()
  const [bio, setBio] = useState(false)
  useEffect(() => { void bioAvailable().then(setBio) }, [])
  return (
    <Shell step={[3, 3]}>
      {step === 'pin' && <><PinPad title={tr('Choose a PIN for Medora', 'اختر رمز PIN لميدورا')} onDone={(p) => { setFirst(p); setStep('again'); setErr(undefined) }} error={err} /><Button className="mt-3 w-full" onClick={() => go(st, 'ready')}>{tr('Not now', 'ليس الآن')}</Button><p className="mt-3 text-meta text-ink-2">{tr('Medora asks for it when you open the app after 5 minutes away.', 'يطلبه ميدورا عند فتح التطبيق بعد غياب 5 دقائق.')}</p></>}
      {step === 'again' && <PinPad title={tr('Enter the PIN again', 'أدخل رمز PIN مرة أخرى')} onDone={async (p) => { if (p !== first) { setErr(tr('The two PINs are different. Start again.', 'الرمزان مختلفان. ابدأ من جديد.')); setStep('pin'); return } const h = await hashPin(p); st.set((o) => ({ ...o, account: { ...o.account, pin: h } })); if (bio) setStep('bio'); else go(st, 'ready') }} />}
      {step === 'bio' && (
        <>
          <h1 className="text-h1 font-semibold">{tr('Use Face ID or your fingerprint?', 'استخدام Face ID أو بصمة الإصبع؟')}</h1>
          <p className="mt-2 text-body">{tr('Instead of typing the PIN each time. The PIN still works.', 'بدلًا من كتابة الرمز كل مرة. يبقى الرمز صالحًا.')}</p>
          <Button variant="primary" icon={Fingerprint} className="mt-6 w-full" onClick={async () => { const id = await bioRegister(); if (id) { localStorage.setItem(BIO_KEY, id); go(st, 'ready', { faceId: true }) } }}>{tr('Turn it on', 'تفعيله')}</Button>
          <Button className="mt-3 w-full" onClick={() => go(st, 'ready')}>{tr('Not now', 'ليس الآن')}</Button>
        </>
      )}
    </Shell>
  )
}

// ---------------------------------------------------------------- lock
export function Lock() {
  const { tr } = useT()
  const st = useStore()
  const [err, setErr] = useState<string>()
  const [tries, setTries] = useState(0)
  const [forgot, setForgot] = useState(false)
  const unlock = () => st.set((o) => ({ ...o, account: { ...o.account, locked: false } }))
  const bioId = localStorage.getItem(BIO_KEY)
  return (
    <Shell>
      <p className="text-h2 font-semibold text-mark">Medora</p>
      {!forgot ? (
        <>
          <div className="mt-6"><PinPad title={tr('Enter your PIN', 'أدخل رمز PIN')} error={err} onDone={async (p) => { if ((await hashPin(p)) === st.account.pin) unlock(); else { setTries(tries + 1); setErr(tr('That PIN is not right.', 'رمز PIN غير صحيح.')) } }} /></div>
          {st.account.faceId && bioId && <Button icon={Fingerprint} className="mt-3 w-full" onClick={async () => { if (await bioCheck(bioId)) unlock() }}>{tr('Use Face ID or fingerprint', 'استخدام Face ID أو البصمة')}</Button>}
          <button type="button" onClick={() => setForgot(true)} className="mt-3 min-h-12 text-body font-semibold underline underline-offset-4">{tr('I forgot my PIN', 'نسيت رمز PIN')}</button>
          {tries >= 3 && <p className="mt-2 text-meta text-ink-2">{tr('After 3 wrong tries, you can sign in again with a code instead.', 'بعد 3 محاولات خاطئة، يمكنك تسجيل الدخول مجددًا برمز.')}</p>}
        </>
      ) : (
        <>
          <h1 className="mt-6 text-h1 font-semibold">{tr('Sign in again to choose a new PIN', 'سجّل الدخول مجددًا لاختيار رمز جديد')}</h1>
          <p className="mt-2 text-body">{tr('Your record stays on this phone. We send a code to', 'يبقى سجلك على هذا الهاتف. نرسل رمزًا إلى')} <bdi dir="ltr">{st.account.contact}</bdi>.</p>
          <Button variant="primary" className="mt-6 w-full" onClick={() => st.set((o) => ({ ...o, account: { ...o.account, locked: false, pin: undefined, faceId: false, stage: 'code' } }))}>{tr('Send the code', 'إرسال الرمز')}</Button>
          <Button className="mt-3 w-full" onClick={() => setForgot(false)}>{tr('Back', 'رجوع')}</Button>
        </>
      )}
    </Shell>
  )
}
/** Locks after 5 minutes away when a PIN is set. */
export function useAutoLock() {
  const st = useStore()
  useEffect(() => {
    let away = 0
    const f = () => { if (document.hidden) away = Date.now(); else if (away && st.account.pin && Date.now() - away > 5 * 60_000) st.set((o) => ({ ...o, account: { ...o.account, locked: true } })) }
    document.addEventListener('visibilitychange', f)
    return () => document.removeEventListener('visibilitychange', f)
  }, [st])
}

// ---------------------------------------------------------------- settings
export function Settings() {
  const { tr, l, lang } = useT()
  const nav = useNav()
  const st = useStore()
  const { s, set } = useSettings()
  const me = st.people.find((p) => p.relation === 'self') ?? st.people[0]
  const [out, setOut] = useState<null | 'one' | 'all'>(null)
  return (
    <>
      <BackHeader label={tr('Profile and settings', 'الملف الشخصي والإعدادات')} />
      <Page>
        <div className="flex items-center gap-4"><Avatar p={me} size={64} /><div className="min-w-0"><h1 className="text-h1 font-semibold [overflow-wrap:anywhere]">{l(me.name)}</h1>{st.account.contact && <bdi dir="ltr" className="block text-meta text-ink-2 [overflow-wrap:anywhere]">{st.account.contact}</bdi>}</div></div>
        <SectionHead title={tr('Family', 'العائلة')} />
        <RowGroup>
          {st.people.filter((p) => p.relation !== 'self').map((p) => <Row key={p.id} title={l(p.name)} meta={relationText(p.relation, tr)} onClick={() => nav.go({ name: 'family', id: p.id })} />)}
          <Row icon={UserPlus} title={tr('Add a family member', 'إضافة فرد من العائلة')} onClick={() => nav.go({ name: 'family-add' })} />
        </RowGroup>
        <SectionHead title={tr('Reading and language', 'القراءة واللغة')} />
        <Card className="px-4 pb-4">
          <Choice label={tr('Language', 'اللغة')} value={lang} onChange={(v) => set({ lang: v })} options={[['en', 'English'], ['ar', 'العربية']]} />
          {lang === 'ar' && <Choice label="الأرقام" value={s.numerals} onChange={(v) => set({ numerals: v })} options={[['western', '0123456789'], ['arabic', '٠١٢٣٤٥٦٧٨٩']]} />}
          <TextSizePick />
          <Choice<Region> label={tr('Where you live', 'مكان إقامتك')} value={st.account.region} onChange={(v) => st.set((o) => ({ ...o, account: { ...o.account, region: v } }))} options={[['sa', tr('Saudi Arabia', 'السعودية'), tr('Emergency 997 · mental health 937', 'الطوارئ 997 · الصحة النفسية 937')], ['us', tr('United States', 'الولايات المتحدة'), tr('Emergency 911 · crisis line 988', 'الطوارئ 911 · خط الأزمات 988')]]} />
        </Card>
        <SectionHead title={tr('Notifications', 'الإشعارات')} />
        <Card className="divide-y divide-line">
          {(['results', 'visits', 'reminders'] as const).map((k) => <Switch key={k} label={{ results: tr('New results', 'نتائج جديدة'), visits: tr('Visit notes ready to check', 'ملاحظات زيارة جاهزة للمراجعة'), reminders: tr('Appointment reminders', 'تذكير بالمواعيد') }[k]} sub={tr('The message never shows health details.', 'لا تُظهر الرسالة أي معلومات صحية.')} on={st.notifications[k]} onChange={(v) => st.set((o) => ({ ...o, notifications: { ...o.notifications, [k]: v } }))} />)}
        </Card>
        <SectionHead title={tr('Privacy and security', 'الخصوصية والأمان')} />
        <RowGroup>
          <Row icon={Shield} title={tr('Privacy choices', 'خيارات الخصوصية')} onClick={() => nav.go({ name: 'privacy' })} />
          <Row icon={KeyRound} title={tr('PIN and Face ID', 'رمز PIN وFace ID')} meta={st.account.pin ? tr('PIN on', 'الرمز مفعّل') : tr('Off', 'متوقف')} onClick={() => nav.go({ name: 'security' })} />
          <Row icon={Download} title={tr('Download my data', 'تنزيل بياناتي')} onClick={() => nav.go({ name: 'export' })} />
          <Row icon={Trash2} title={tr('Delete my account', 'حذف حسابي')} onClick={() => nav.go({ name: 'delete' })} />
        </RowGroup>
        <SectionHead title={tr('Help', 'المساعدة')} />
        <RowGroup>
          <Row icon={HelpCircle} title={tr('Help and questions', 'المساعدة والأسئلة')} onClick={() => nav.go({ name: 'help' })} />
          <Row icon={Type} title={tr('Test build', 'نسخة التجربة')} meta={st.code ? tr('Reading is set up', 'القراءة مفعّلة') : tr('Reading not set up', 'القراءة غير مفعّلة')} onClick={() => nav.go({ name: 'testbuild' })} />
        </RowGroup>
        {st.account.sample && <div className="mt-5"><Notice title={tr('A sample record is loaded', 'تم تحميل سجل تجريبي')}>{tr('Nadia’s record is made up, to show how Medora works.', 'سجل نادية مُختلق لإظهار طريقة عمل ميدورا.')}<Button className="mt-3 w-full" onClick={() => { st.removeSample(); nav.setTab('home'); nav.showToast(tr('Sample record removed', 'أُزيل السجل التجريبي')) }}>{tr('Remove the sample record', 'إزالة السجل التجريبي')}</Button></Notice></div>}
        <SectionHead title={tr('Sign out', 'تسجيل الخروج')} />
        {!out ? (
          <RowGroup>
            <Row icon={LogOut} title={tr('Sign out', 'تسجيل الخروج')} onClick={() => setOut('one')} />
            <Row icon={LogOut} title={tr(`Sign out of all devices (${st.account.devices})`, `تسجيل الخروج من كل الأجهزة (${st.account.devices})`)} onClick={() => setOut('all')} />
          </RowGroup>
        ) : (
          <Notice tone="warn" title={out === 'one' ? tr('Sign out on this phone?', 'تسجيل الخروج على هذا الهاتف؟') : tr('Sign out on every device?', 'تسجيل الخروج على كل الأجهزة؟')}>
            {tr('The record stays in your account. You sign in again with a code.', 'يبقى السجل في حسابك. تسجّل الدخول مجددًا برمز.')}
            <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => st.set((o) => ({ ...o, account: { ...o.account, stage: 'signin', devices: out === 'all' ? 1 : o.account.devices, locked: false } }))}>{tr('Sign out', 'تسجيل الخروج')}</Button><Button className="flex-1" onClick={() => setOut(null)}>{tr('Cancel', 'إلغاء')}</Button></div>
          </Notice>
        )}
        <p className="mt-6 text-center text-meta text-ink-2">Medora · {tr('test build', 'نسخة تجربة')} {CONSENT_VERSION}</p>
      </Page>
    </>
  )
}

export function Privacy() {
  const { tr, fmt, l } = useT()
  const st = useStore()
  const [hist, setHist] = useState(false)
  const label: Record<string, [string, string]> = { storage: ['Keep documents', 'حفظ المستندات'], ai: ['AI reading and answers', 'القراءة والإجابة بالذكاء الاصطناعي'], abroad: ['Processing outside my region', 'المعالجة خارج منطقتي'], recording: ['Visit recording agreed', 'الموافقة على تسجيل زيارة'], family: ['Family sharing agreed', 'الموافقة على مشاركة العائلة'], 'family-withdrawn': ['Family sharing withdrawn', 'سحب موافقة مشاركة العائلة'] }
  return (
    <>
      <BackHeader label={tr('Privacy choices', 'خيارات الخصوصية')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Privacy choices', 'خيارات الخصوصية')}</h1>
        <div className="mt-4"><Consents /></div>
        <Button className="mt-5 w-full" onClick={() => setHist(!hist)}>{hist ? tr('Hide the history', 'إخفاء السجل') : tr('See every choice you made', 'عرض كل اختياراتك')}</Button>
        {hist && (st.consents.length ? (
          <ul className="mt-4 space-y-3">{st.consents.slice().reverse().map((c) => (
            <li key={c.id} className="rounded-card border border-line bg-card px-4 py-3">
              <p className="text-body font-semibold">{tr(...label[c.key])}: {c.on ? tr('on', 'مفعّل') : tr('off', 'متوقف')}{c.person && ` · ${l(st.people.find((p) => p.id === c.person)?.short ?? { en: '', ar: '' })}`}</p>
              <p className="text-meta text-ink-2">{fmt.date(c.at.slice(0, 10))}, <bdi dir="ltr">{c.at.slice(11, 16)}</bdi> · {tr('wording version', 'إصدار النص')} <bdi dir="ltr">{c.version}</bdi></p>
              <p dir="auto" className="mt-1 text-meta">“{c.text}”</p>
            </li>
          ))}</ul>
        ) : <p className="mt-4 text-body text-ink-2">{tr('No choices yet.', 'لا توجد اختيارات بعد.')}</p>)}
      </Page>
    </>
  )
}

export function Security() {
  const { tr } = useT()
  const st = useStore()
  const [changing, setChanging] = useState(false)
  const [bio, setBio] = useState(false)
  useEffect(() => { void bioAvailable().then(setBio) }, [])
  return (
    <>
      <BackHeader label={tr('PIN and Face ID', 'رمز PIN وFace ID')} />
      <Page>
        {changing ? <PinPad title={tr('Choose a new PIN', 'اختر رمزًا جديدًا')} onDone={async (p) => { const h = await hashPin(p); st.set((o) => ({ ...o, account: { ...o.account, pin: h } })); setChanging(false) }} /> : (
          <>
            <h1 className="text-h1 font-semibold">{tr('PIN and Face ID', 'رمز PIN وFace ID')}</h1>
            <Card className="mt-4 divide-y divide-line">
              <Switch label={tr('Ask for a PIN', 'طلب رمز PIN')} sub={tr('When you open Medora after 5 minutes away.', 'عند فتح ميدورا بعد غياب 5 دقائق.')} on={Boolean(st.account.pin)} onChange={(v) => (v ? setChanging(true) : st.set((o) => ({ ...o, account: { ...o.account, pin: undefined, faceId: false } })))} />
              {st.account.pin && (bio ? <Switch label={tr('Face ID or fingerprint', 'Face ID أو البصمة')} on={st.account.faceId} onChange={async (v) => { if (!v) return st.set((o) => ({ ...o, account: { ...o.account, faceId: false } })); const id = await bioRegister(); if (id) { localStorage.setItem(BIO_KEY, id); st.set((o) => ({ ...o, account: { ...o.account, faceId: true } })) } }} />
                : <p className="px-4 py-3 text-meta text-ink-2">{tr('Face ID and fingerprint are not available in this browser.', 'Face ID والبصمة غير متاحين في هذا المتصفح.')}</p>)}
            </Card>
            {st.account.pin && <Button className="mt-4 w-full" onClick={() => setChanging(true)}>{tr('Change the PIN', 'تغيير الرمز')}</Button>}
            <Button className="mt-3 w-full" onClick={() => st.set((o) => ({ ...o, account: { ...o.account, locked: Boolean(o.account.pin) } }))} >{tr('Lock Medora now', 'قفل ميدورا الآن')}</Button>
          </>
        )}
      </Page>
    </>
  )
}

export function Export() {
  const { tr } = useT()
  const st = useStore()
  const [done, setDone] = useState(false)
  const download = () => {
    const { set: _s, consentOn: _c, setConsent: _sc, loadSample: _l, removeSample: _r, notify: _n, results: _re, setOnlineOverride: _o, setCode: _sco, code: _code, online: _on, ...data } = st
    void _s; void _c; void _sc; void _l; void _r; void _n; void _re; void _o; void _sco; void _code; void _on
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([JSON.stringify({ exported: new Date().toISOString(), ...data }, null, 2)], { type: 'application/json' }))
    a.download = `medora-${TODAY}.json`; a.click(); setDone(true)
  }
  return (
    <>
      <BackHeader label={tr('Download my data', 'تنزيل بياناتي')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Download my data', 'تنزيل بياناتي')}</h1>
        <p className="mt-2 text-body">{tr('One file with everything in your account: people, documents’ details, what was read, medicines, visits, summaries and your privacy choices. Page pictures and recordings stay on this phone.', 'ملف واحد بكل ما في حسابك: الأشخاص، وتفاصيل المستندات، وما قُرئ، والأدوية، والزيارات، والملخصات، واختيارات الخصوصية. صور الصفحات والتسجيلات تبقى على هذا الهاتف.')}</p>
        <Button variant="primary" icon={Download} className="mt-6 w-full" onClick={download}>{tr('Download the file', 'تنزيل الملف')}</Button>
        {done && <div className="mt-4"><Notice title={tr('The file is in your downloads', 'الملف في مجلد التنزيلات')}>{tr('Keep it somewhere safe: it has health details.', 'احفظه في مكان آمن، ففيه معلومات صحية.')}</Notice></div>}
      </Page>
    </>
  )
}

export function DeleteAccount() {
  const { tr } = useT()
  const [sure, setSure] = useState(false)
  const del = async () => {
    localStorage.clear(); sessionStorage.clear()
    await new Promise((ok) => { const r = indexedDB.deleteDatabase('medora-pages'); r.onsuccess = r.onerror = r.onblocked = () => ok(null) })
    location.href = '/'
  }
  return (
    <>
      <BackHeader label={tr('Delete my account', 'حذف حسابي')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Delete my account', 'حذف حسابي')}</h1>
        <p className="mt-2 text-body">{tr('Everything is deleted: every person’s record, documents, recordings, summaries and links. This can’t be undone. You may want to download your data first.', 'يُحذف كل شيء: سجل كل شخص، والمستندات، والتسجيلات، والملخصات، والروابط. لا يمكن التراجع عن ذلك. قد ترغب في تنزيل بياناتك أولًا.')}</p>
        <Card className="mt-4 px-4 py-2"><Tick label={tr('I understand everything will be deleted', 'أفهم أن كل شيء سيُحذف')} on={sure} onChange={setSure} /></Card>
        <button type="button" disabled={!sure} onClick={() => void del()} className="mt-6 min-h-12 w-full rounded-full bg-err-fill px-5 text-lead font-semibold text-white disabled:opacity-50">{tr('Delete everything', 'حذف كل شيء')}</button>
      </Page>
    </>
  )
}

export function TestBuild() {
  const { tr } = useT()
  const st = useStore()
  const [c, setC] = useState('')
  return (
    <>
      <BackHeader label={tr('Test build', 'نسخة التجربة')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Test build', 'نسخة التجربة')}</h1>
        <p className="mt-2 text-body">{tr('Reading documents, visit notes and AI answers need the test access code. It is kept on this phone until you forget it here.', 'تحتاج قراءة المستندات وملاحظات الزيارات وإجابات الذكاء الاصطناعي إلى رمز التجربة. يُحفظ على هذا الهاتف حتى تحذفه هنا.')}</p>
        {st.code ? <div className="mt-4"><Notice title={tr('Reading is set up', 'القراءة مفعّلة')}><Button className="mt-3 w-full" onClick={() => st.setCode('')}>{tr('Forget the code', 'نسيان الرمز')}</Button></Notice></div> : (
          <><Field label={tr('Test access code', 'رمز التجربة')} value={c} onChange={setC} type="password" autoComplete="off" dir="ltr" /><Button variant="primary" className="mt-4 w-full" disabled={!c.trim()} onClick={() => { st.setCode(c.trim()); setC('') }}>{tr('Save', 'حفظ')}</Button></>
        )}
        <SectionHead title={tr('Sample record', 'السجل التجريبي')} />
        {st.account.sample ? <Button className="w-full" onClick={() => st.removeSample()}>{tr('Remove the sample record', 'إزالة السجل التجريبي')}</Button> : <Button className="w-full" onClick={() => st.loadSample()}>{tr('Load the sample record', 'تحميل السجل التجريبي')}</Button>}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- family
export function FamilyAdd() {
  const { tr, lang } = useT()
  const nav = useNav()
  const st = useStore()
  const [name, setName] = useState('')
  const [rel, setRel] = useState<Person['relation'] | ''>('')
  const [born, setBorn] = useState('')
  const [agree, setAgree] = useState(false)
  const a = age(born)
  const child = a !== null && a < 18
  const save = () => {
    const id = uid(), at = new Date().toISOString()
    const text = child ? tr(`I am ${name}'s parent or legal guardian.`, `أنا والد ${name} أو وليّ أمره القانوني.`) : tr(`${name} agreed that I keep their health record in Medora.`, `وافق ${name} على أن أحتفظ بسجله الصحي في ميدورا.`)
    st.set((o) => ({ ...o, people: [...o.people, { id, name: { en: name.trim(), ar: name.trim() }, short: { en: name.trim().split(/\s+/)[0], ar: name.trim().split(/\s+/)[0] }, relation: rel || 'other', born: born || undefined, agreement: { by: child ? 'guardian' : 'self', at } }],
      consents: [...o.consents, { id: uid(), key: 'family', on: true, text, version: CONSENT_VERSION, at, person: id }] }))
    nav.back(); nav.showToast(tr(`${name.trim().split(/\s+/)[0]} was added`, `أُضيف ${name.trim().split(/\s+/)[0]}`))
    void lang
  }
  return (
    <>
      <BackHeader label={tr('Add a family member', 'إضافة فرد من العائلة')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Add a family member', 'إضافة فرد من العائلة')}</h1>
        <Field label={tr('Their name', 'الاسم')} value={name} onChange={setName} dir="auto" />
        <Choice<Person['relation'] | ''> label={tr('They are your', 'صلة القرابة')} value={rel} onChange={setRel} options={(['mother', 'father', 'daughter', 'son', 'spouse', 'other'] as const).map((r) => [r, relationText(r, tr)])} />
        <Field label={tr('Date of birth', 'تاريخ الميلاد')} type="date" value={born} onChange={setBorn} dir="ltr" />
        {born && (
          <Card className="mt-4 px-4 py-2">
            <Tick on={agree} onChange={setAgree} label={child ? tr('I am their parent or legal guardian', 'أنا والده أو وليّ أمره القانوني') : tr('They agreed that I keep their record', 'وافق على أن أحتفظ بسجله')}
              sub={child ? tr('They are under 18.', 'عمره أقل من 18 عامًا.') : tr('They can ask you to stop at any time. Their agreement is saved with the date.', 'يمكنه أن يطلب منك التوقف في أي وقت. تُحفظ موافقته مع التاريخ.')} />
          </Card>
        )}
        <Button variant="primary" className="mt-6 w-full" disabled={!name.trim() || !rel || !born || !agree} onClick={save}>{tr('Add', 'إضافة')}</Button>
      </Page>
    </>
  )
}

export function FamilyMember({ id }: { id: string }) {
  const { tr, l, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const { set } = useSettings()
  const p = st.people.find((x) => x.id === id)
  const [confirm, setConfirm] = useState<null | 'withdraw' | 'remove'>(null)
  if (!p) return <><BackHeader label={tr('Family', 'العائلة')} /><Page><p className="text-body">{tr('This person is no longer in Medora.', 'لم يعد هذا الشخص في ميدورا.')}</p></Page></>
  const activity = [
    ...st.docs.filter((d) => d.person === id).map((d) => ({ at: d.added, what: tr(`Document added: ${d.title.en}`, `أُضيف مستند: ${d.title.ar}`) })),
    ...st.visits.filter((v) => v.person === id).map((v) => ({ at: v.date, what: tr('Visit recorded', 'سُجّلت زيارة') })),
    ...st.briefs.filter((b) => b.person === id).map((b) => ({ at: b.created, what: tr('Summary made', 'أُعدّ ملخص') })),
    ...st.consents.filter((c) => c.person === id).map((c) => ({ at: c.at, what: c.key === 'family' ? tr('Agreement saved', 'حُفظت الموافقة') : c.key === 'family-withdrawn' ? tr('Agreement withdrawn', 'سُحبت الموافقة') : tr('Recording agreed', 'تمت الموافقة على التسجيل') })),
  ].sort((a, b) => b.at.localeCompare(a.at))
  const removeAll = (key?: 'family-withdrawn') => {
    st.set((o) => ({ ...o, people: o.people.filter((x) => x.id !== id), docs: o.docs.filter((d) => d.person !== id), meds: o.meds.filter((m) => m.person !== id), allergies: o.allergies.filter((a) => a.person !== id), conditions: o.conditions.filter((c) => c.person !== id), appts: o.appts.filter((a) => a.person !== id), visits: o.visits.filter((v) => v.person !== id), briefs: o.briefs.filter((b) => b.person !== id), chats: o.chats.filter((c) => c.person !== id),
      consents: key ? [...o.consents, { id: uid(), key, on: false, text: `Sharing withdrawn for ${p.name.en}.`, version: CONSENT_VERSION, at: new Date().toISOString(), person: id }] : o.consents }))
    set({ person: (st.people.find((x) => x.relation === 'self')?.id ?? 'nadia') as never })
    nav.back(); nav.showToast(tr(`${l(p.short)}'s record was removed`, `أُزيل سجل ${l(p.short)}`))
  }
  return (
    <>
      <BackHeader label={tr('Family', 'العائلة')} />
      <Page>
        <div className="flex items-center gap-4"><Avatar p={p} size={64} /><div><h1 className="text-h1 font-semibold">{l(p.name)}</h1><p className="text-meta text-ink-2">{relationText(p.relation, tr)}{p.born && ` · ${fmt.date(p.born)}`}</p></div></div>
        <Card className="mt-4 px-4 py-3">
          <p className="text-body font-semibold">{p.agreement?.by === 'guardian' ? tr('You are their parent or guardian', 'أنت والده أو وليّ أمره') : p.agreement ? tr('They agreed to share their record with you', 'وافق على مشاركة سجله معك') : tr('No agreement saved', 'لا توجد موافقة محفوظة')}</p>
          {p.agreement && <p className="text-meta text-ink-2">{tr('Saved on', 'حُفظت في')} {fmt.date(p.agreement.at.slice(0, 10))}</p>}
        </Card>
        <Button variant="primary" icon={Users} className="mt-4 w-full" onClick={() => { set({ person: p.id as never }); nav.setTab('home') }}>{tr(`Open ${l(p.short)}'s record`, `فتح سجل ${l(p.short)}`)}</Button>
        <SectionHead title={tr('Activity', 'النشاط')} />
        {activity.length ? <ul className="space-y-2">{activity.map((x, i) => <li key={i} className="text-body"><span className="text-meta text-ink-2">{fmt.date(x.at.slice(0, 10))}</span> · {x.what}</li>)}</ul> : <p className="text-body text-ink-2">{tr('Nothing yet.', 'لا شيء بعد.')}</p>}
        <SectionHead title={tr('Manage', 'إدارة')} />
        {!confirm ? (
          <RowGroup>
            {p.agreement?.by === 'self' && <Row title={tr('They asked to stop sharing', 'طلب إيقاف المشاركة')} onClick={() => setConfirm('withdraw')} />}
            <Row icon={Trash2} title={tr(`Remove ${l(p.short)} from Medora`, `إزالة ${l(p.short)} من ميدورا`)} onClick={() => setConfirm('remove')} />
          </RowGroup>
        ) : (
          <Notice tone="err" title={confirm === 'withdraw' ? tr('Stop sharing and delete their record?', 'إيقاف المشاركة وحذف سجله؟') : tr(`Remove ${l(p.short)} and delete their record?`, `إزالة ${l(p.short)} وحذف سجله؟`)}>
            {tr('Their documents, visits and summaries are deleted from your account. This can’t be undone.', 'تُحذف مستنداته وزياراته وملخصاته من حسابك. لا يمكن التراجع عن ذلك.')}
            <div className="mt-3 flex gap-2"><Button className="flex-1" onClick={() => removeAll(confirm === 'withdraw' ? 'family-withdrawn' : undefined)}>{tr('Delete', 'حذف')}</Button><Button className="flex-1" onClick={() => setConfirm(null)}>{tr('Cancel', 'إلغاء')}</Button></div>
          </Notice>
        )}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- notifications
export function Notifications() {
  const { tr, l, fmt } = useT()
  const nav = useNav()
  const st = useStore()
  const list = st.notices.slice().sort((a, b) => b.at.localeCompare(a.at))
  const open = (id: string, go?: string) => {
    st.set((o) => ({ ...o, notices: o.notices.map((n) => (n.id === id ? { ...n, read: true } : n)) }))
    if (!go) return
    const [name, gid] = go.split(':')
    if (name === 'labs') nav.setTab('records', { name: 'records', seg: 'labs' })
    else if (name === 'visit') nav.setTab('visits', { name: 'visit', id: gid })
    else if (name === 'check') nav.setTab('home', { name: 'check', id: gid })
    else nav.go({ name, id: gid })
  }
  return (
    <>
      <BackHeader label={tr('Notifications', 'الإشعارات')} />
      <Page>
        <div className="flex items-center justify-between gap-3">
          <h1 className="text-h1 font-semibold">{tr('Notifications', 'الإشعارات')}</h1>
          {list.some((n) => !n.read) && <button type="button" onClick={() => st.set((o) => ({ ...o, notices: o.notices.map((n) => ({ ...n, read: true })) }))} className="min-h-12 px-1 text-body font-semibold underline underline-offset-4">{tr('Mark all as read', 'تعليم الكل كمقروء')}</button>}
        </div>
        {list.length ? (
          <ul className="mt-4 divide-y divide-line rounded-card border border-line bg-card">
            {list.map((n) => (
              <li key={n.id}>
                <button type="button" onClick={() => open(n.id, n.go)} className="flex w-full min-h-14 items-start gap-3 px-4 py-3.5 text-start active:bg-tint">
                  <Bell aria-hidden size={20} className="mt-1 shrink-0" />
                  <span className="min-w-0 flex-1">
                    <span className={cx('block text-body', !n.read && 'font-semibold')}>{l(n.title)}{!n.read && <span className="sr-only">, {tr('not read', 'غير مقروء')}</span>}</span>
                    <span className="block text-meta text-ink-2">{l(n.body)} · {fmt.date(n.at.slice(0, 10))}</span>
                  </span>
                  {!n.read && <span className="mt-1 shrink-0 text-meta font-semibold">{tr('New', 'جديد')}</span>}
                  {n.go && <ChevronRight aria-hidden size={20} className="mt-1 shrink-0 rtl:-scale-x-100" />}
                </button>
              </li>
            ))}
          </ul>
        ) : <p className="mt-4 text-body text-ink-2">{tr('No notifications.', 'لا توجد إشعارات.')}</p>}
        <p className="mt-4 text-meta text-ink-2">{tr('Messages on your lock screen never show health details.', 'الرسائل على شاشة القفل لا تُظهر أي معلومات صحية.')}</p>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- help
const HELP: { id: string; q: [string, string]; a: [string, string] }[] = [
  { id: 'read', q: ['How does Medora read a document?', 'كيف يقرأ ميدورا المستند؟'], a: ['AI reads the page and lists the results, medicines and allergies it finds. You compare each line with the page and fix anything wrong. Nothing is saved until you do.', 'يقرأ الذكاء الاصطناعي الصفحة ويعدّد النتائج والأدوية والحساسية التي يجدها. تقارن كل سطر بالصفحة وتصحح أي خطأ. لا يُحفظ شيء قبل ذلك.'] },
  { id: 'judge', q: ['Why doesn’t Medora say what a result means?', 'لماذا لا يقول ميدورا ماذا تعني النتيجة؟'], a: ['Only your doctor can say what a result means for you. Medora shows the value, the range the lab printed and any flag the lab printed, exactly as they are.', 'وحده طبيبك يستطيع أن يقول ماذا تعني النتيجة لك. يعرض ميدورا القيمة والنطاق الذي طبعه المختبر وأي علامة طبعها، كما هي تمامًا.'] },
  { id: 'who', q: ['Who can see my record?', 'من يستطيع رؤية سجلي؟'], a: ['Only you, on the devices where you signed in. A doctor sees a summary only if you send a link and its code, and only until the link ends or you turn it off.', 'أنت فقط، على الأجهزة التي سجّلت الدخول عليها. لا يرى الطبيب الملخص إلا إذا أرسلت له رابطًا ورمزه، وحتى ينتهي الرابط أو توقفه.'] },
  { id: 'record', q: ['Is it legal to record my visit?', 'هل يجوز تسجيل زيارتي؟'], a: ['Always ask first. Medora starts recording only after you confirm everyone agreed, and saves that agreement with the visit.', 'اسأل دائمًا أولًا. لا يبدأ ميدورا التسجيل إلا بعد أن تؤكد موافقة الجميع، ويحفظ تلك الموافقة مع الزيارة.'] },
  { id: 'emergency', q: ['What if it’s an emergency?', 'ماذا لو كانت حالة طارئة؟'], a: ['Medora is not for emergencies. In Saudi Arabia call 997; for mental health, 937. In the United States call 911; for a crisis, 988.', 'ميدورا ليس للطوارئ. في السعودية اتصل بـ 997، وللصحة النفسية 937. في الولايات المتحدة اتصل بـ 911، وللأزمات 988.'] },
]
export function Help({ id }: { id?: string }) {
  const { tr } = useT()
  const nav = useNav()
  const h = HELP.find((x) => x.id === id)
  return (
    <>
      <BackHeader label={tr('Help', 'المساعدة')} />
      <Page>
        {h ? <><h1 className="text-h1 font-semibold">{tr(...h.q)}</h1><p className="mt-3 text-lead">{tr(...h.a)}</p></> : (
          <><h1 className="text-h1 font-semibold">{tr('Help and questions', 'المساعدة والأسئلة')}</h1><RowGroup className="mt-4">{HELP.map((x) => <Row key={x.id} title={tr(...x.q)} onClick={() => nav.go({ name: 'help', id: x.id })} />)}</RowGroup></>
        )}
      </Page>
    </>
  )
}

