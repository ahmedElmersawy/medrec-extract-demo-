// The one-page doctor brief: its content, how it is drawn (same on the phone and on the doctor's page), and the
// link. The brief is encrypted on the phone with a key made from the link's # part and the access code, so the
// test server only ever holds ciphertext and a wrong code can't open it.
import type React from 'react'
import type { L } from './data'

export type BriefLab = { name: L; value: string; unit: string; range: string; flag: string | null; date: string; status: 'above' | 'within' | 'below' | null; source: string }
/** One original document in a full packet. `files` are data URLs, filled in only when the packet is shared. */
export type PacketDoc = { id: string; title: L; kind: string; date: string; source: L; pages: number; attached: boolean
  /** Why it is here when it is outside the chosen dates, or what it is. */
  why?: 'ecg' | 'discharge' | 'wishes'; files?: { name: string; mime: string; data: string }[] }
export type BriefContent = {
  made: string; lang: 'en' | 'ar' | 'both'; person: L; born?: string; appt?: { doctor: L; date: string }; days: number; from?: string; to?: string
  allergies: L[]; conditions: L[]; meds: { name: string; dose: L; source: string; since?: string }[]; labs: BriefLab[]; visits: L[]; questions: string[]; note: string; draft: boolean
  type?: 'brief' | 'packet'; bloodType?: string; emergency?: { name: string; phone: string }; docs?: PacketDoc[]
  /** Sections the person switched off: the page says so instead of "none". */
  off?: ('allergies' | 'meds' | 'labs' | 'visits')[]
  /** Packet: medicines on the list that are blood thinners or insulin, found by name. */
  alert?: { name: string; dose: L; what: 'thin' | 'insulin' }[]
  /** Packet: what the person typed for the emergency room. */
  er?: { implants?: string; surgeries?: string; pregnant?: 'yes' | 'no'; baseline?: string; language?: string; insurance?: string; doctor?: { name: string; phone: string }; decider?: { name: string; relation: string; phone: string } }
}

const W = {
  en: { title: 'Visit summary', ptitle: 'Medical packet: cover sheet', blood: 'Blood type (from the patient)', first: 'First, for the emergency team', alert: 'Blood thinners and insulin on the medicine list', noAlert: 'None on the medicine list', thin: 'blood thinner', insulin: 'insulin', implants: 'Implants and devices (from the patient)', pregnant: 'Pregnant (from the patient)', yes: 'Yes', no: 'No', decider: 'Decides for the patient if they cannot (from the patient)', fromP: 'From the patient', surgeries: 'Past operations', baseline: 'Usual memory and getting about', doctor: 'Usual doctor', language: 'Language', insurance: 'Insurance', off: 'Not included by the patient', whyEcg: 'newest ECG, older than the dates above', whyDis: 'hospital discharge summary, outside the dates above', whyWish: "form about the patient's wishes, signed by the patient", emerg: 'Emergency contact', since: 'since', docs: 'Original documents in this packet', attached: 'attached', listed: 'listed only, the original is not attached', pages: (n: number) => (n === 1 ? '1 page' : `${n} pages`), between: (a: string, b: string) => `From documents dated ${a} to ${b}`, period: (d: number) => (d === 0 ? 'From all documents' : `From documents in the last ${d === 365 ? '12 months' : d + ' days'}`), for: 'Patient', born: 'Born', visit: 'Visit', allergies: 'Allergies', conditions: 'Conditions', meds: 'Medicines', labs: 'Recent results', visits: 'Recent visits', questions: 'Questions from the patient', note: 'Note from the patient', none: 'None in the documents', range: 'Lab range', flag: 'printed flag', src: 'Source', draft: 'DRAFT – not checked by the patient yet', foot: 'Prepared by the patient from their documents. Not checked by a clinician.', above: "Above the lab's range", within: "Within the lab's range", below: "Below the lab's range" },
  ar: { title: 'ملخص الزيارة', ptitle: 'الملف الطبي الكامل: صفحة الغلاف', blood: 'فصيلة الدم (من المريض)', first: 'أولًا، لفريق الطوارئ', alert: 'مميعات الدم والإنسولين في قائمة الأدوية', noAlert: 'لا يوجد في قائمة الأدوية', thin: 'مميع للدم', insulin: 'إنسولين', implants: 'الأجهزة والزرعات في الجسم (من المريض)', pregnant: 'حامل (من المريضة)', yes: 'نعم', no: 'لا', decider: 'من يقرر عن المريض إن لم يستطع (من المريض)', fromP: 'من المريض', surgeries: 'العمليات السابقة', baseline: 'الذاكرة والحركة المعتادة', doctor: 'الطبيب المعتاد', language: 'اللغة', insurance: 'التأمين', off: 'لم يضمّنه المريض', whyEcg: 'أحدث تخطيط للقلب، أقدم من التواريخ أعلاه', whyDis: 'ملخص الخروج من المستشفى، خارج التواريخ أعلاه', whyWish: 'نموذج عن رغبات المريض، وقّعه المريض', emerg: 'جهة الاتصال للطوارئ', since: 'منذ', docs: 'المستندات الأصلية في هذا الملف', attached: 'مرفق', listed: 'مذكور فقط، الأصل غير مرفق', pages: (n: number) => (n === 1 ? 'صفحة واحدة' : `${n} صفحات`), between: (a: string, b: string) => `من المستندات المؤرخة من ${a} إلى ${b}`, period: (d: number) => (d === 0 ? 'من كل المستندات' : `من مستندات آخر ${d === 365 ? '12 شهرًا' : d + ' يومًا'}`), for: 'المريض', born: 'تاريخ الميلاد', visit: 'الزيارة', allergies: 'الحساسية', conditions: 'الحالات الصحية', meds: 'الأدوية', labs: 'أحدث النتائج', visits: 'الزيارات الأخيرة', questions: 'أسئلة من المريض', note: 'ملاحظة من المريض', none: 'لا يوجد في المستندات', range: 'نطاق المختبر', flag: 'العلامة المطبوعة', src: 'المصدر', draft: 'مسودة – لم يراجعها المريض بعد', foot: 'أعدّه المريض من مستنداته. لم يراجعه أي طبيب.', above: 'أعلى من نطاق المختبر', within: 'ضمن نطاق المختبر', below: 'أقل من نطاق المختبر' },
}
const date = (iso: string, lang: 'en' | 'ar') => new Intl.DateTimeFormat(lang === 'ar' ? 'ar-u-ca-gregory-nu-latn' : 'en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(iso.slice(0, 10) + 'T12:00:00Z'))

/** One language of the brief. Plain type, black on white, prints on one A4 or Letter page. */
export function BriefPage({ b, lang }: { b: BriefContent; lang: 'en' | 'ar' }) {
  const w = W[lang]
  const off = (k: NonNullable<BriefContent['off']>[number]) => b.off?.includes(k) ?? false
  const H = ({ children }: { children: string }) => <h3 className="mt-4 border-b border-ink pb-1 text-[0.9375rem] font-bold uppercase tracking-wide">{children}</h3>
  const List = ({ items }: { items: React.ReactNode[] }) => items.length ? <ul className="mt-1.5 list-disc space-y-0.5 ps-5">{items.map((x, i) => <li key={i}>{x}</li>)}</ul> : <p className="mt-1.5 text-ink-2">{w.none}</p>
  return (
    <article lang={lang} dir={lang === 'ar' ? 'rtl' : 'ltr'} className={`paper relative bg-white px-5 py-5 text-[0.9375rem] leading-snug text-[#111] ${lang === 'ar' ? 'font-ar' : ''}`}>
      {b.draft && <p className="mb-3 rounded bg-warn-bg px-3 py-2 text-center font-bold text-warn">{w.draft}</p>}
      <header className="border-b-2 border-ink pb-2">
        <h2 className="text-[1.375rem] font-bold">{b.type === 'packet' ? w.ptitle : w.title}</h2>
        <p><b>{w.for}:</b> {b.person[lang]}{b.born && <> · <b>{w.born}:</b> {date(b.born, lang)}</>}</p>
        {b.type !== 'packet' && b.bloodType && <p><b>{w.blood}:</b> <bdi dir="ltr">{b.bloodType}</bdi></p>}
        {b.type !== 'packet' && b.emergency && (b.emergency.name || b.emergency.phone) && <p><b>{w.emerg}:</b> {b.emergency.name}{b.emergency.phone && <> · <bdi dir="ltr">{b.emergency.phone}</bdi></>}</p>}
        {b.appt && <p><b>{w.visit}:</b> {b.appt.doctor[lang]} · {date(b.appt.date, lang)}</p>}
        <p className="text-ink-2">{b.from && b.to ? w.between(date(b.from, lang), date(b.to, lang)) : w.period(b.days)} · {date(b.made, lang)}</p>
      </header>
      {b.type === 'packet' && (
        <section className="mt-3 border-2 border-ink px-3 py-2">
          <h3 className="text-[0.9375rem] font-bold uppercase tracking-wide">{w.first}</h3>
          <p className="mt-1"><b>{w.allergies}:</b> {off('allergies') ? <span className="text-ink-2">{w.off}</span> : b.allergies.length ? b.allergies.map((x) => x[lang]).join('; ') : w.none}</p>
          <p><b>{w.alert}:</b> {off('meds') ? <span className="text-ink-2">{w.off}</span> : b.alert?.length ? b.alert.map((m, i) => <span key={i}>{i > 0 && '; '}<bdi dir="ltr">{m.name}</bdi> {m.dose[lang]} ({w[m.what]})</span>) : w.noAlert}</p>
          {b.er?.implants && <p><b>{w.implants}:</b> <bdi>{b.er.implants}</bdi></p>}
          {b.er?.pregnant && <p><b>{w.pregnant}:</b> {w[b.er.pregnant]}</p>}
          {b.bloodType && <p><b>{w.blood}:</b> <bdi dir="ltr">{b.bloodType}</bdi></p>}
          {b.emergency && <p><b>{w.emerg}:</b> {b.emergency.name}{b.emergency.phone && <> · <bdi dir="ltr">{b.emergency.phone}</bdi></>}</p>}
          {b.er?.decider && <p><b>{w.decider}:</b> {b.er.decider.name}{b.er.decider.relation && ` (${b.er.decider.relation})`}{b.er.decider.phone && <> · <bdi dir="ltr">{b.er.decider.phone}</bdi></>}</p>}
        </section>
      )}
      {b.type !== 'packet' && <><H>{w.allergies}</H>{off('allergies') ? <p className="mt-1.5 text-ink-2">{w.off}</p> : <List items={b.allergies.map((x) => x[lang])} />}</>}
      {b.conditions.length > 0 && <><H>{w.conditions}</H><List items={b.conditions.map((x) => x[lang])} /></>}
      <H>{w.meds}</H>{off('meds') ? <p className="mt-1.5 text-ink-2">{w.off}</p> : <List items={b.meds.map((m) => <><bdi dir="ltr">{m.name}</bdi>: {m.dose[lang]}{m.since && <span className="text-ink-2"> · {w.since} {date(m.since, lang)}</span>}</>)} />}
      <H>{w.labs}</H>
      {off('labs') ? <p className="mt-1.5 text-ink-2">{w.off}</p> : b.labs.length ? (
        <table className="mt-1.5 w-full border-collapse text-start">
          <tbody>{b.labs.map((r, i) => (
            <tr key={i} className="border-b border-line align-top">
              <td className="py-1 pe-2 font-semibold">{r.name[lang]}<span className="block text-[0.8125rem] font-normal text-ink-2">{date(r.date, lang)}</span></td>
              <td className="py-1 pe-2"><bdi dir="ltr" className="whitespace-nowrap font-semibold">{r.value} {r.unit}</bdi><span className="block text-[0.8125rem] text-ink-2">{w.range}: <bdi dir="ltr" className="whitespace-nowrap">{r.range || '–'}</bdi></span></td>
              <td className="py-1 text-[0.8125rem]">{r.status && w[r.status]}{r.flag && <> · {w.flag} <bdi dir="ltr">“{r.flag}”</bdi></>}</td>
            </tr>
          ))}</tbody>
        </table>
      ) : <p className="mt-1.5 text-ink-2">{w.none}</p>}
      {b.visits.length > 0 && <><H>{w.visits}</H><List items={b.visits.map((x) => x[lang])} /></>}
      {b.questions.length > 0 && <><H>{w.questions}</H><ol className="mt-1.5 list-decimal space-y-0.5 ps-5">{b.questions.map((q, i) => <li key={i}><bdi>{q}</bdi></li>)}</ol></>}
      {b.er && (b.er.surgeries || b.er.baseline || b.er.doctor || b.er.language || b.er.insurance) && (<>
        <H>{w.fromP}</H>
        <dl className="mt-1.5 space-y-0.5">
          {([['surgeries', b.er.surgeries], ['baseline', b.er.baseline], ['doctor', b.er.doctor && [b.er.doctor.name, b.er.doctor.phone].filter(Boolean).join(' · ')], ['language', b.er.language], ['insurance', b.er.insurance]] as const).filter(([, v]) => v).map(([k, v]) => <div key={k}><dt className="inline font-semibold">{w[k]}: </dt><dd dir="auto" className="inline whitespace-pre-line">{v}</dd></div>)}
        </dl>
      </>)}
      {b.note.trim() && <><H>{w.note}</H><p dir="auto" className="mt-1.5">{b.note}</p></>}
      {b.docs && b.docs.length > 0 && <><H>{w.docs}</H><List items={b.docs.map((d) => <>{d.title[lang]} · {date(d.date, lang)} · {d.source[lang]} · {w.pages(d.pages)} <span className="text-ink-2">({d.why && `${w[d.why === 'ecg' ? 'whyEcg' : d.why === 'discharge' ? 'whyDis' : 'whyWish']}, `}{d.attached ? w.attached : w.listed})</span></>)} /></>}
      <footer className="mt-5 border-t border-line pt-2 text-[0.8125rem] text-ink-2">{w.foot}</footer>
    </article>
  )
}

// ---------------------------------------------------------------- the link
const b64u = (b: ArrayBuffer | Uint8Array) => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
const unb64u = (s: string) => Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))
async function keyOf(secret: string, code: string, use: KeyUsage) {
  const raw = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(`${secret}:${code}`))
  return crypto.subtle.importKey('raw', raw, 'AES-GCM', false, [use])
}
export const newCode = () => String(crypto.getRandomValues(new Uint32Array(1))[0] % 1_000_000).padStart(6, '0')

export type Expiry = '24h' | '7d' | 'once' | 'manual'
export async function makeLink(b: BriefContent, expiry: Expiry, meta: { profile: string; ids: string[] }): Promise<{ id: string; owner: string; url: string; code: string; expiresAt: string } | null> {
  if (!crypto.subtle) return null
  const secret = b64u(crypto.getRandomValues(new Uint8Array(18)))
  const code = newCode()
  const iv = crypto.getRandomValues(new Uint8Array(12))
  const ct = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, await keyOf(secret, code, 'encrypt'), new TextEncoder().encode(JSON.stringify(b)))
  const r = await fetch('/share/new', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ data: `${b64u(iv)}.${b64u(ct)}`, expiry, packet_type: b.type === 'packet' ? 'full_packet' : 'brief', included_record_ids: meta.ids, profile_id: meta.profile }) }).catch(() => null)
  if (!r?.ok) return null
  const j = (await r.json()) as { id: string; owner: string; expiresAt: string }
  return { id: j.id, owner: j.owner, url: `${location.origin}/doctor.html#${j.id}.${secret}`, code, expiresAt: j.expiresAt }
}
export async function linkStatus(id: string, owner: string) {
  const r = await fetch(`/share/status/${id}`, { headers: { 'x-owner': owner } }).catch(() => null)
  return r?.ok ? ((await r.json()) as { opens: { at: string; device: string }[]; expiresAt: string; revoked: boolean; views: number; usedUp: boolean }) : null
}
export async function revokeLink(id: string, owner: string) {
  const r = await fetch(`/share/revoke/${id}`, { method: 'POST', headers: { 'x-owner': owner } }).catch(() => null)
  return Boolean(r?.ok)
}
export type Fetched = { ok: true; data: string; expiresAt: string; expiry: Expiry } | { ok: false; why: 'gone' | 'expired' | 'revoked' | 'broken' | 'used' }
export async function fetchLink(id: string): Promise<Fetched> {
  const r = await fetch(`/share/open/${id}`, { cache: 'no-store' }).catch(() => null)
  if (!r) return { ok: false, why: 'broken' }
  const j = (await r.json().catch(() => ({}))) as { data?: string; expiresAt?: string; expiry?: Expiry; error?: string }
  if (!r.ok) return { ok: false, why: j.error === 'expired' ? 'expired' : j.error === 'revoked' ? 'revoked' : j.error === 'used' ? 'used' : 'gone' }
  return { ok: true, data: j.data ?? '', expiresAt: j.expiresAt ?? '', expiry: j.expiry ?? '7d' }
}
export async function unseal(data: string, secret: string, code: string): Promise<BriefContent | null> {
  try {
    const [iv, ct] = data.split('.')
    const plain = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: unb64u(iv) }, await keyOf(secret, code, 'decrypt'), unb64u(ct))
    return JSON.parse(new TextDecoder().decode(plain)) as BriefContent
  } catch { return null }
}
