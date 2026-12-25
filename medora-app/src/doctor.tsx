// The recipient's page (@14): read-only. Enter the code the patient gave, then the quick visit brief, or the full
// medical packet: the cover sheet at the top and the original documents below, each to open or download.
// Nothing here can change the record or reach anything the patient didn't put in this link.
import '@fontsource-variable/inter'
import '@fontsource/ibm-plex-sans-arabic/400.css'
import '@fontsource/ibm-plex-sans-arabic/600.css'
import '@fontsource/ibm-plex-sans-arabic/700.css'
import './styles.css'
import { StrictMode, useMemo, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { BriefPage, fetchLink, unseal, type BriefContent, type Fetched, type PacketDoc } from './briefdoc'
import { download, makeZip, sizeText } from './lib/packet'

const [ID, SECRET] = location.hash.replace(/^#/, '').split('.')
history.replaceState(null, '', location.pathname) // the key leaves the address bar once read
const ar = (navigator.language || '').startsWith('ar')
document.documentElement.lang = ar ? 'ar' : 'en'; document.documentElement.dir = ar ? 'rtl' : 'ltr'

const W = ar
  ? { title: 'معلومات طبية من مريض', code: 'رمز الدخول', codeHint: 'الرمز المكوّن من 6 أرقام الذي أعطاك إياه المريض.', open: 'فتح', wrong: 'هذا الرمز غير صحيح. تحقق منه مع المريض.', opening: 'جارٍ الفتح…', gone: 'هذا الرابط لم يعد يعمل.', expired: 'انتهت صلاحية هذا الرابط. اطلب من المريض رابطًا جديدًا.', revoked: 'أوقف المريض هذا الرابط.', used: 'كان هذا الرابط لفتح واحد، وقد فُتح من قبل. اطلب من المريض رابطًا جديدًا.', broken: 'هذا الرابط غير مكتمل. اطلب من المريض إرساله مرة أخرى.', print: 'طباعة', until: 'يعمل هذا الرابط حتى', untilOff: 'يعمل هذا الرابط حتى يوقفه المريض', once: 'هذا الرابط لفتح واحد فقط. لن يعمل مرة أخرى بعد إغلاق هذه الصفحة.', ro: 'للقراءة فقط. أعدّه المريض من مستنداته. لم يراجعه أي طبيب.', docs: 'المستندات الأصلية', openDoc: 'عرض', hide: 'إخفاء', dl: 'تنزيل', all: 'تنزيل الكل (ZIP)', notAttached: 'لم يرفق المريض الأصل', pdfNote: 'ملف PDF: افتحه أو نزّله.' }
  : { title: 'Medical information from a patient', code: 'Access code', codeHint: 'The 6-digit code the patient gave you.', open: 'Open', wrong: 'That code is not right. Check it with the patient.', opening: 'Opening…', gone: 'This link no longer works.', expired: 'This link has expired. Ask the patient for a new one.', revoked: 'The patient turned this link off.', used: 'This link was for one opening and has been opened already. Ask the patient for a new one.', broken: 'This link is not complete. Ask the patient to send it again.', print: 'Print', until: 'This link works until', untilOff: 'This link works until the patient turns it off', once: 'This link was for one opening. It will not open again after you close this page.', ro: 'Read-only. Prepared by the patient from their documents. Not checked by a clinician.', docs: 'Original documents', openDoc: 'Show', hide: 'Hide', dl: 'Download', all: 'Download all (ZIP)', notAttached: 'The patient did not attach the original', pdfNote: 'PDF file: open or download it.' }
const toBlob = async (u: string) => (await fetch(u)).blob()
// A date-only value (2026-12-14) is a calendar day, not a moment: read it at noon UTC so no time zone moves it.
const day = (iso: string) => new Date(iso.length === 10 ? iso + 'T12:00:00Z' : iso).toLocaleDateString(ar ? 'ar-u-nu-latn' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric', ...(iso.length === 10 ? { timeZone: 'UTC' } : {}) })

function DocItem({ d }: { d: PacketDoc }) {
  const lang = ar ? 'ar' : 'en'
  const bytes = (d.files ?? []).reduce((a, f) => a + Math.floor((f.data.length - f.data.indexOf(',') - 1) * 0.75), 0)
  return (
    <details className="group border-b border-line last:border-b-0">
      <summary className="flex min-h-14 cursor-pointer list-none items-center gap-3 px-4 py-3 [&::-webkit-details-marker]:hidden">
        <span className="min-w-0 flex-1">
          <span className="block text-body font-semibold">{d.title[lang]}</span>
          <span className="block text-meta text-ink-2">{day(d.date)} · {d.source[lang]} · {d.files?.length ? sizeText(bytes, ar) : W.notAttached}</span>
        </span>
        {d.files?.length ? <span className="text-meta font-semibold text-mark"><span className="group-open:hidden">{W.openDoc}</span><span className="hidden group-open:inline">{W.hide}</span></span> : null}
      </summary>
      {d.files?.length ? (
        <div className="space-y-3 px-4 pb-4">
          {d.files.map((f) => (
            <div key={f.name}>
              {f.mime.startsWith('image/') ? <img src={f.data} alt={`${d.title[lang]} · ${f.name}`} className="w-full rounded-lg border border-line bg-white" /> : <p className="text-meta text-ink-2">{W.pdfNote}</p>}
              <div className="mt-2 flex flex-wrap gap-2">
                {f.mime === 'application/pdf' && <button type="button" onClick={() => void toBlob(f.data).then((b) => window.open(URL.createObjectURL(b), '_blank'))} className="min-h-12 rounded-full border border-field bg-card px-5 text-body font-semibold">{W.openDoc}</button>}
                <button type="button" onClick={() => void toBlob(f.data).then((b) => download(b, f.name))} className="min-h-12 rounded-full border border-field bg-card px-5 text-body font-semibold">{W.dl} <bdi dir="ltr" className="font-normal text-ink-2">{f.name}</bdi></button>
              </div>
            </div>
          ))}
        </div>
      ) : null}
    </details>
  )
}

function Doctor() {
  const [code, setCode] = useState('')
  const [busy, setBusy] = useState(false)
  const [wrong, setWrong] = useState(false)
  const [fetched, setFetched] = useState<Fetched | null>(ID && SECRET ? null : { ok: false, why: 'broken' })
  const [brief, setBrief] = useState<BriefContent | null>(null)
  const submit = async () => {
    setBusy(true); setWrong(false)
    const f = fetched ?? (await fetchLink(ID)) // fetched once; a wrong code is retried on this page only
    setFetched(f)
    if (f.ok) { const b = await unseal(f.data, SECRET, code.trim()); if (b) setBrief(b); else setWrong(true) }
    setBusy(false)
  }
  const fail = fetched && !fetched.ok ? fetched.why : null
  const attached = useMemo(() => (brief?.docs ?? []).flatMap((d) => d.files ?? []), [brief])
  const zipAll = async () => {
    const files = await Promise.all(attached.map(async (f) => ({ name: f.name, blob: await toBlob(f.data) })))
    download(await makeZip(files), `${brief!.person.en} medical packet.zip`)
  }
  return (
    <main className="mx-auto max-w-[760px] px-5 py-6">
      {!brief && (
        <div className="mx-auto max-w-[420px]">
          <h1 className="text-h1 font-semibold">{W.title}</h1>
          {fail ? <p role="alert" className="mt-4 rounded-card bg-err-bg px-4 py-3 text-body text-err">{W[fail]}</p> : (
            <form onSubmit={(e) => { e.preventDefault(); void submit() }} className="mt-4">
              <label htmlFor="code" className="block text-body font-semibold">{W.code}</label>
              <p className="text-meta text-ink-2">{W.codeHint}</p>
              <input id="code" value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, '').slice(0, 6))} inputMode="numeric" autoComplete="one-time-code" dir="ltr"
                className="mt-1.5 block min-h-12 w-full rounded-xl border border-field bg-card px-4 text-center text-lead tracking-[0.3em] outline-none focus:border-mark" aria-invalid={wrong || undefined} />
              {wrong && <p role="alert" className="mt-1 text-meta font-semibold text-err">{W.wrong}</p>}
              <button type="submit" disabled={code.length !== 6 || busy} className="mt-4 min-h-12 w-full rounded-full bg-accent px-5 text-lead font-semibold text-white disabled:opacity-50">{busy ? W.opening : W.open}</button>
            </form>
          )}
          <p className="mt-6 text-meta text-ink-2">{W.ro}</p>
        </div>
      )}
      {brief && fetched?.ok && (
        <>
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3 print:hidden">
            <p className="text-meta text-ink-2">{fetched.expiry === 'once' ? W.once : fetched.expiry === 'manual' ? W.untilOff : `${W.until} ${day(fetched.expiresAt)}`}</p>
            <button type="button" onClick={() => print()} className="min-h-12 rounded-full border border-field bg-card px-5 text-body font-semibold">{W.print}</button>
          </div>
          <div id="brief-print" className="space-y-6">
            {(brief.lang === 'both' ? (['en', 'ar'] as const) : [brief.lang]).map((lg) => <div key={lg} className="rounded-card border border-line print:break-after-page print:border-0"><BriefPage b={brief} lang={lg} /></div>)}
          </div>
          {brief.type === 'packet' && (brief.docs?.length ?? 0) > 0 && (
            <section aria-labelledby="docs" className="mt-6 print:hidden">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 id="docs" className="text-h2 font-semibold">{W.docs}</h2>
                {attached.length > 0 && <button type="button" onClick={() => void zipAll()} className="min-h-12 rounded-full bg-accent px-5 text-body font-semibold text-white">{W.all}</button>}
              </div>
              <div className="mt-3 overflow-hidden rounded-card border border-line bg-card">{brief.docs!.map((d) => <DocItem key={d.id} d={d} />)}</div>
            </section>
          )}
          <p className="mt-6 text-meta text-ink-2">{W.ro}</p>
        </>
      )}
    </main>
  )
}

createRoot(document.getElementById('root')!).render(<StrictMode><Doctor /></StrictMode>)
