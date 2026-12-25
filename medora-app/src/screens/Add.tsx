// Stage 2: adding a document. Who it is for, the source, permission, the pages, the type, reading in the
// background, "Check what was read" beside the real page, saving with Undo, and every error.
import { ArrowDown, ArrowUp, Camera, Check, FileWarning, Lock, Pencil, RotateCw, Trash2, TriangleAlert, Undo2, UserRound, WifiOff } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { BackHeader, CodeBox, Page } from '../chrome'
import type { DocKind } from '../data'
import { useSettings, useT } from '../i18n'
import { api, upload } from '../lib/api'
import { checkPhoto, classifyLink, readFile, type Issue, type Page as FilePage } from '../lib/pages'
import { dropPages, getPages, putPages } from '../lib/pagestore'
import { useNav } from '../nav'
import { currentCode, SAMPLE_PAGE_IMAGE, SAMPLE_VALUES, uid, useStore, type Doc, type Job, type JobError, type ReadValue } from '../store'
import { Button, Card, Choice, cx, Field, Loading, Notice, Row, RowGroup, SectionHead, Tick, usePerson } from '../ui'
import { previewQuery } from '../lib/preview'

/** Files chosen in this session (File objects cannot be saved in localStorage). */
const draft: { pages: FilePage[]; source: 'scan' | 'photo' | 'file' | 'shared' } = { pages: [], source: 'file' }
const previews = new Map<string, string[]>() // job id → page images for the check screen

const KINDS: DocKind[] = ['lab', 'prescription', 'imaging', 'ecg', 'visit', 'discharge', 'other']
function guessKind(name: string): DocKind {
  const n = name.toLowerCase()
  if (/lab|result|panel|cbc|a1c|glucose|تحليل|مختبر/.test(n)) return 'lab'
  if (/rx|prescri|وصفة/.test(n)) return 'prescription'
  if (/\b(ecg|ekg)\b|electrocardio|تخطيط/.test(n)) return 'ecg'
  if (/x-?ray|mri|ct|scan|ultra|echo|أشعة/.test(n)) return 'imaging'
  if (/discharge|خروج/.test(n)) return 'discharge'
  if (/visit|summary|note|ملخص/.test(n)) return 'visit'
  return 'lab'
}
const PERM_KEY = 'medora.v8.perm'
const permSeen = (k: string) => (JSON.parse(localStorage.getItem(PERM_KEY) || '{}') as Record<string, boolean>)[k]
const markPerm = (k: string) => localStorage.setItem(PERM_KEY, JSON.stringify({ ...JSON.parse(localStorage.getItem(PERM_KEY) || '{}'), [k]: true }))

function ForBar() {
  const { t } = useT()
  const nav = useNav()
  const { short } = usePerson()
  return (
    <div className="mb-4 flex flex-wrap items-center gap-x-2 rounded-card bg-tint px-4 py-1">
      <span className="py-2 text-body font-semibold">{t.forP(short)}</span><span aria-hidden>·</span>
      <button type="button" onClick={() => nav.openSheet('person')} className="min-h-12 min-w-12 px-1 text-body font-semibold underline underline-offset-4">{t.change}</button>
    </div>
  )
}

// ---------------------------------------------------------------- entry: one route per source
export function AddSource({ src }: { src: string }) {
  if (src === 'scan') return <Scan />
  if (src === 'photo' || src === 'file') return <Pick kind={src} />
  if (src === 'link') return <LinkAdd />
  if (src === 'hospital') return <Hospital />
  return <Pick kind="file" />
}

function Permission({ what, onOk }: { what: 'camera' | 'photos' | 'files'; onOk: () => void }) {
  const { tr } = useT()
  const nav = useNav()
  const text = {
    camera: [tr('Medora needs the camera', 'يحتاج ميدورا إلى الكاميرا'), tr('To take pictures of your paper pages. The pictures stay on this phone until you choose to read them. Your phone will ask you next.', 'لتصوير أوراقك. تبقى الصور على هذا الهاتف حتى تختار قراءتها. سيسألك هاتفك بعد ذلك.')],
    photos: [tr('Medora needs your photos', 'يحتاج ميدورا إلى صورك'), tr('Only the picture you choose is used. Medora does not see your other photos.', 'تُستخدم الصورة التي تختارها فقط. لا يرى ميدورا صورك الأخرى.')],
    files: [tr('Choose a file', 'اختيار ملف'), tr('Only the file you choose is used. PDF and photos work best.', 'يُستخدم الملف الذي تختاره فقط. ملفات PDF والصور هي الأفضل.')],
  }[what]
  return (
    <Card className="px-5 py-6">
      <h1 className="text-h1 font-semibold">{text[0]}</h1>
      <p className="mt-2 text-body">{text[1]}</p>
      <Button variant="primary" className="mt-6 w-full" onClick={() => { markPerm(what); onOk() }}>{tr('Continue', 'متابعة')}</Button>
      <Button className="mt-3 w-full" onClick={nav.back}>{tr('Not now', 'ليس الآن')}</Button>
    </Card>
  )
}

function NotAllowed({ what, onOther }: { what: 'camera' | 'photos'; onOther: () => void }) {
  const { tr } = useT()
  return (
    <Card className="px-5 py-6">
      <h1 className="text-h1 font-semibold">{what === 'camera' ? tr('The camera is not allowed', 'الكاميرا غير مسموح بها') : tr('Photos are not allowed', 'الصور غير مسموح بها')}</h1>
      <p className="mt-2 text-body">{tr('To allow it, open your phone’s Settings, find your browser or Medora, and turn on the camera. Then come back here.', 'للسماح بها، افتح إعدادات الهاتف، واختر المتصفح أو ميدورا، وفعّل الكاميرا، ثم عد إلى هنا.')}</p>
      <Button variant="primary" className="mt-6 w-full" onClick={onOther}>{tr('Choose a photo or file instead', 'اختيار صورة أو ملف بدلًا من ذلك')}</Button>
    </Card>
  )
}

// ---------------------------------------------------------------- scan: live camera, pages count up
function Scan() {
  const { tr, fmt } = useT()
  const nav = useNav()
  const [stage, setStage] = useState<'ask' | 'cam' | 'denied' | 'none'>(permSeen('camera') ? 'cam' : 'ask')
  const [pages, setPages] = useState<{ id: string; file: File; url: string; issue: Issue | null }[]>([])
  const [problem, setProblem] = useState<{ issue: Issue; idx: number } | null>(null)
  const video = useRef<HTMLVideoElement>(null)
  const stream = useRef<MediaStream | null>(null)
  useEffect(() => {
    if (stage !== 'cam') return
    let off = false
    navigator.mediaDevices?.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1920 } } })
      .then((s) => { if (off) { s.getTracks().forEach((t) => t.stop()); return } stream.current = s; if (video.current) { video.current.srcObject = s; void video.current.play() } })
      .catch((e) => setStage(e?.name === 'NotAllowedError' ? 'denied' : 'none'))
    if (!navigator.mediaDevices) setStage('none')
    return () => { off = true; stream.current?.getTracks().forEach((t) => t.stop()) }
  }, [stage])
  const snap = async () => {
    const v = video.current; if (!v || !v.videoWidth) return
    const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight
    c.getContext('2d')!.drawImage(v, 0, 0)
    const blob = await new Promise<Blob | null>((r) => c.toBlob(r, 'image/jpeg', 0.9)); if (!blob) return
    const f = new File([blob], `page-${pages.length + 1}.jpg`, { type: 'image/jpeg' })
    const ck = await checkPhoto(f)
    const pg = { id: uid(), file: ck?.file ?? f, url: ck?.preview ?? URL.createObjectURL(f), issue: ck?.issue ?? null }
    setPages((o) => [...o, pg])
    if (pg.issue && pg.issue !== 'blank') setProblem({ issue: pg.issue, idx: pages.length })
  }
  const move = (i: number, d: -1 | 1) => setPages((o) => { const a = [...o]; const j = i + d; if (j < 0 || j >= a.length) return o; [a[i], a[j]] = [a[j], a[i]]; return a })
  const done = () => {
    draft.pages = pages.map((p, i) => ({ id: p.id, file: p.file, kind: 'photo', name: tr(`Scanned page ${i + 1}`, `صفحة ${i + 1}`), previews: [p.url], pages: 1, issue: p.issue, hash: p.id }))
    draft.source = 'scan'
    nav.replace({ name: 'add-review' })
  }
  return (
    <>
      <BackHeader label={tr('Scan paper pages', 'تصوير أوراق')} />
      <Page>
        <ForBar />
        {stage === 'ask' && <Permission what="camera" onOk={() => setStage('cam')} />}
        {stage === 'denied' && <NotAllowed what="camera" onOther={() => nav.replace({ name: 'add', id: 'photo' })} />}
        {stage === 'none' && <NotAllowed what="camera" onOther={() => nav.replace({ name: 'add', id: 'photo' })} />}
        {stage === 'cam' && (
          <>
            <div className="relative overflow-hidden rounded-card bg-black">
              <video ref={video} playsInline muted className="block aspect-[3/4] w-full object-cover" aria-label={tr('Camera view', 'عرض الكاميرا')} />
              <p className="absolute inset-x-0 bottom-0 bg-black/70 px-4 py-2 text-center text-meta text-white">{tr('Hold the phone flat above the page', 'أمسك الهاتف فوق الورقة بشكل مستوٍ')}</p>
            </div>
            {problem && <div className="mt-3"><PhotoProblem issue={problem.issue} onRetake={() => { setPages((o) => o.filter((_, i) => i !== problem.idx)); setProblem(null) }} onKeep={() => setProblem(null)} /></div>}
            <Button variant={pages.length ? 'secondary' : 'primary'} icon={Camera} className="mt-4 w-full" onClick={snap}>{pages.length ? tr(`Take page ${pages.length + 1}`, `تصوير الصفحة ${fmt.int(pages.length + 1)}`) : tr('Take a picture', 'التقاط صورة')}</Button>
            {pages.length > 0 && (
              <>
                <SectionHead title={tr(`${pages.length} ${pages.length === 1 ? 'page' : 'pages'} so far`, `${fmt.int(pages.length)} صفحات حتى الآن`)} />
                <ul className="space-y-2">
                  {pages.map((p, i) => (
                    <li key={p.id} className="flex items-center gap-3 rounded-card border border-line bg-card p-2">
                      <img src={p.url} alt={tr(`Page ${i + 1}`, `الصفحة ${i + 1}`)} className="h-16 w-12 rounded object-cover" />
                      <span className="flex-1 text-body font-semibold">{tr(`Page ${i + 1}`, `الصفحة ${fmt.int(i + 1)}`)}</span>
                      <button type="button" aria-label={tr('Move earlier', 'تقديم')} disabled={i === 0} onClick={() => move(i, -1)} className="grid size-12 place-items-center rounded-full disabled:opacity-30"><ArrowUp aria-hidden size={20} /></button>
                      <button type="button" aria-label={tr('Move later', 'تأخير')} disabled={i === pages.length - 1} onClick={() => move(i, 1)} className="grid size-12 place-items-center rounded-full disabled:opacity-30"><ArrowDown aria-hidden size={20} /></button>
                      <button type="button" aria-label={tr('Delete this page', 'حذف هذه الصفحة')} onClick={() => setPages((o) => o.filter((x) => x.id !== p.id))} className="grid size-12 place-items-center rounded-full text-err"><Trash2 aria-hidden size={20} /></button>
                    </li>
                  ))}
                </ul>
                <Button variant="primary" className="mt-4 w-full" onClick={done}>{tr(`Save as one document (${pages.length} ${pages.length === 1 ? 'page' : 'pages'})`, `حفظ كمستند واحد (${fmt.int(pages.length)} صفحات)`)}</Button>
              </>
            )}
          </>
        )}
      </Page>
    </>
  )
}

function PhotoProblem({ issue, onRetake, onKeep }: { issue: Issue; onRetake: () => void; onKeep?: () => void }) {
  const { tr } = useT()
  const what = issue === 'blur' ? tr('The picture is blurry.', 'الصورة غير واضحة.') : issue === 'glare' ? tr('There is a bright reflection on the page.', 'يوجد لمعان قوي على الورقة.') : issue === 'dark' ? tr('The picture is too dark.', 'الصورة مظلمة جدًا.') : issue === 'blank' ? tr('No writing can be seen.', 'لا تظهر أي كتابة.') : tr('Part of the page is cut off.', 'جزء من الورقة مقطوع.')
  return (
    <Notice tone="warn" icon={TriangleAlert} title={what}>
      <p>{tr('Medora may not read it correctly.', 'قد لا يقرؤها ميدورا بشكل صحيح.')}</p>
      <Button variant="primary" className="mt-3 w-full" onClick={onRetake}>{tr('Take it again', 'التقطها مرة أخرى')}</Button>
      {onKeep && <button type="button" onClick={onKeep} className="mt-1 min-h-12 w-full text-body font-semibold underline underline-offset-4">{tr('Use it anyway', 'استخدامها على أي حال')}</button>}
    </Notice>
  )
}

// ---------------------------------------------------------------- photo or file
type Refusal = 'locked' | 'unsupported' | 'big' | 'empty' | 'broken'
function Pick({ kind }: { kind: 'photo' | 'file' }) {
  const { tr } = useT()
  const nav = useNav()
  const input = useRef<HTMLInputElement>(null)
  const [stage, setStage] = useState<'ask' | 'pick' | 'busy' | Refusal>(permSeen(kind === 'photo' ? 'photos' : 'files') ? 'pick' : 'ask')
  useEffect(() => { if (stage === 'pick') input.current?.click() }, [stage])
  const chosen = async (files: FileList | null) => {
    if (!files?.length) return
    setStage('busy')
    const out: FilePage[] = []
    for (const f of Array.from(files)) {
      const r = await readFile(f)
      if (!('file' in r)) return setStage(r.kind as Refusal)
      out.push(r)
    }
    draft.pages = out; draft.source = kind
    nav.replace({ name: 'add-review' })
  }
  return (
    <>
      <BackHeader label={kind === 'photo' ? tr('Photo from your phone', 'صورة من هاتفك') : tr('PDF or file', 'ملف PDF أو غيره')} />
      <Page>
        <ForBar />
        <input ref={input} type="file" hidden accept={kind === 'photo' ? 'image/*' : 'application/pdf,image/*,.pdf,.jpg,.jpeg,.png,.heic'} multiple={kind === 'file'} onChange={(e) => void chosen(e.target.files)} />
        {(stage === 'pick' || stage === 'busy') && <h1 className="sr-only">{kind === 'photo' ? tr('Photo from your phone', 'صورة من هاتفك') : tr('PDF or file', 'ملف PDF أو غيره')}</h1>}
        {stage === 'ask' && <Permission what={kind === 'photo' ? 'photos' : 'files'} onOk={() => setStage('pick')} />}
        {stage === 'pick' && <Card className="px-5 py-6"><p className="text-body">{tr('Choose the document on your phone.', 'اختر المستند من هاتفك.')}</p><Button variant="primary" className="mt-4 w-full" onClick={() => input.current?.click()}>{kind === 'photo' ? tr('Choose a photo', 'اختيار صورة') : tr('Choose a file', 'اختيار ملف')}</Button></Card>}
        {stage === 'busy' && <Loading text={tr('Opening the document on this phone…', 'جارٍ فتح المستند على هذا الهاتف…')} />}
        {['locked', 'unsupported', 'big', 'empty', 'broken'].includes(stage) && <FileError why={stage as Refusal} onRetry={() => setStage('pick')} />}
      </Page>
    </>
  )
}

export function FileError({ why, onRetry, onCode, onAllow }: { why: Refusal | JobError; onRetry: () => void; onCode?: () => void; onAllow?: () => void }) {
  const { tr } = useT()
  const nav = useNav()
  const text: Record<string, [string, string]> = {
    locked: [tr('This PDF has a password', 'ملف PDF هذا محمي بكلمة مرور'), tr('Open it on your phone, save a copy without the password, then add that copy.', 'افتحه على هاتفك واحفظ نسخة دون كلمة مرور، ثم أضف تلك النسخة.')],
    unsupported: [tr("Medora can't open this kind of file", 'لا يستطيع ميدورا فتح هذا النوع من الملفات'), tr('PDF files and photos (JPG, PNG, HEIC) work.', 'تعمل ملفات PDF والصور (JPG وPNG وHEIC).')],
    big: [tr('This file is too large', 'هذا الملف كبير جدًا'), tr('The limit is 25 MB. Try a photo of each page instead.', 'الحد الأقصى 25 MB. جرّب تصوير كل صفحة بدلًا من ذلك.')],
    empty: [tr('This file is empty', 'هذا الملف فارغ'), tr('Choose the file again, or take a picture of the paper.', 'اختر الملف مرة أخرى، أو صوّر الورقة.')],
    broken: [tr("This file can't be opened", 'تعذّر فتح هذا الملف'), tr('It may be damaged. Download it again and add the new copy.', 'قد يكون تالفًا. نزّله مرة أخرى وأضف النسخة الجديدة.')],
    unreadable: [tr("Nothing readable was found", 'لم يُعثر على شيء يمكن قراءته'), tr('Take a clearer picture in bright light, with the whole page in view.', 'التقط صورة أوضح في إضاءة قوية تظهر فيها الصفحة كاملة.')],
    nothing: [tr('No health details were found', 'لم يُعثر على معلومات صحية'), tr('This may not be a medical document. Check that you chose the right one.', 'قد لا يكون هذا مستندًا طبيًا. تأكد أنك اخترت المستند الصحيح.')],
    offline: [tr('No connection', 'لا يوجد اتصال'), tr('The document is kept on this phone and will be sent when you are back online.', 'المستند محفوظ على هذا الهاتف وسيُرسل عند عودة الاتصال.')],
    service: [tr("Medora couldn't read it this time", 'لم يتمكن ميدورا من قراءته هذه المرة'), tr('Nothing was saved. Try again in a minute.', 'لم يُحفظ شيء. أعد المحاولة بعد دقيقة.')],
    'no-ai': [tr('Reading is turned off', 'القراءة متوقفة'), tr('You turned off AI reading, so the document was saved without reading it. You can turn reading on in Settings.', 'أوقفت القراءة بالذكاء الاصطناعي، لذلك حُفظ المستند دون قراءته. يمكنك تشغيلها من الإعدادات.')],
    'needs-abroad': [tr('Reading needs your permission', 'القراءة تحتاج إلى إذنك'), tr('Medora’s AI service runs on servers outside your region. Medora reads the document only if you allow this. You can change it at any time in Settings › Privacy.', 'تعمل خدمة الذكاء الاصطناعي في ميدورا على خوادم خارج منطقتك. لا يقرأ ميدورا المستند إلا إذا سمحت بذلك. يمكنك تغيير ذلك في أي وقت من الإعدادات › الخصوصية.')],
    'needs-code': [tr('Reading is not set up in this test build', 'القراءة غير مفعّلة في نسخة التجربة هذه'), tr('Enter the test access code to read real documents. You can also see how checking works with the sample page.', 'أدخل رمز التجربة لقراءة مستندات حقيقية. ويمكنك رؤية طريقة المراجعة بالصفحة التجريبية.')],
  }
  const [title, body] = text[why] ?? text.service
  return (
    <Card className="px-5 py-6">
      <FileWarning aria-hidden size={36} className="text-err" />
      <h1 className="mt-3 text-h1 font-semibold">{title}</h1>
      <p className="mt-2 text-body">{body}</p>
      {why === 'needs-code' && onCode && <CodeBox className="mt-5" onSaved={onCode} />}
      {why === 'needs-abroad' && onAllow && <Button variant="primary" className="mt-6 w-full" onClick={onAllow}>{tr('Allow and read', 'السماح والقراءة')}</Button>}
      <Button variant={(why === 'needs-code' && onCode) || (why === 'needs-abroad' && onAllow) ? 'secondary' : 'primary'} className={why === 'needs-abroad' && onAllow ? 'mt-3 w-full' : 'mt-6 w-full'} onClick={onRetry}>{why === 'needs-abroad' ? tr('Not now', 'ليس الآن') : why === 'needs-code' ? tr('Use the sample page', 'استخدام الصفحة التجريبية') : why === 'no-ai' ? tr('Open the record', 'فتح السجل') : tr('Try again', 'أعد المحاولة')}</Button>
      <Button className="mt-3 w-full" onClick={nav.back}>{tr('Back', 'رجوع')}</Button>
    </Card>
  )
}

// ---------------------------------------------------------------- review: the real page, the type, read
export function AddReview() {
  const { t, tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { s } = useSettings()
  const { p, short } = usePerson()
  const pages = draft.pages
  const first = pages[0]
  const [kind, setKind] = useState<DocKind>(guessKind(first?.name ?? ''))
  if (!first) return <><BackHeader label={t.addDoc} /><Page><p className="text-body">{tr('Nothing was chosen.', 'لم يُختر شيء.')}</p><Button className="mt-4" onClick={() => nav.openSheet('add')}>{t.addDoc}</Button></Page></>
  const total = pages.reduce((n, x) => n + x.pages, 0)
  const label = (k: DocKind) => t.kind[k]
  const issue = pages.find((x) => x.issue && x.issue !== 'blank')?.issue
  const dup = st.docs.find((d) => d.person === p.id && d.hash && pages.some((x) => x.hash === d.hash))
  const read = () => {
    const id = uid()
    previews.set(id, pages.flatMap((x) => x.previews))
    const job: Job = { id, person: p.id, kind, title: label(kind), origin: 'upload', pages: total, created: new Date().toISOString(), stage: 'sending', progress: 0, duplicateOf: dup?.id, hash: pages[0].hash }
    st.set((o) => ({ ...o, jobs: [...o.jobs, job] }))
    void Promise.all(pages.flatMap((x) => x.previews).map((u) => fetch(u).then((r) => r.blob()))).then((blobs) => putPages('job:' + id, { kind: 'images', blobs })).catch(() => undefined)
    jobFiles.set(id, pages)
    void runJob(st, job, pages, s.lang)
    nav.showToast(tr(`Reading ${short}'s document. You can keep using Medora.`, `جارٍ قراءة مستند ${short}. يمكنك متابعة استخدام ميدورا.`))
    nav.setTab('home')
  }
  return (
    <>
      <BackHeader label={t.addDoc} />
      <Page>
        <ForBar />
        <h1 className="text-h1 font-semibold">{tr('Is this the right document?', 'هل هذا هو المستند الصحيح؟')}</h1>
        <Card className="mt-4 overflow-hidden">
          {first.previews[0] ? <img src={first.previews[0]} alt={tr('First page', 'الصفحة الأولى')} className="block max-h-[420px] w-full bg-page object-contain" /> : <p className="p-6 text-body">{tr('No picture for this kind of file.', 'لا توجد صورة لهذا النوع من الملفات.')}</p>}
          <div className="border-t border-line px-4 py-3">
            <p className="text-body font-semibold [overflow-wrap:anywhere]">{draft.source === 'scan' ? tr('Scanned pages', 'صفحات مصوّرة') : first.name}</p>
            <p className="text-meta text-ink-2">{tr(`${total} ${total === 1 ? 'page' : 'pages'}`, `${total} صفحات`)}</p>
          </div>
        </Card>
        {issue && <div className="mt-4"><PhotoProblem issue={issue} onRetake={() => nav.replace({ name: 'add', id: draft.source === 'scan' ? 'scan' : 'photo' })} /></div>}
        {dup && <div className="mt-4"><Notice tone="warn" icon={TriangleAlert} title={tr('This document may already be in the record', 'قد يكون هذا المستند في السجل بالفعل')}>{tr(`It matches “${dup.title.en}” from ${dup.date}. You can still add it.`, `يطابق «${dup.title.ar}» بتاريخ ${dup.date}. يمكنك إضافته مع ذلك.`)}</Notice></div>}
        <Choice label={tr('What kind of document is it?', 'ما نوع المستند؟')} value={kind} onChange={setKind}
          options={KINDS.map((k) => [k, label(k), k === guessKind(first.name) ? tr('Medora’s guess', 'تخمين ميدورا') : undefined])} />
        <Button variant="primary" className="mt-6 w-full" onClick={read}>{tr('Read this document', 'قراءة هذا المستند')}</Button>
        <p className="mt-2 text-center text-meta text-ink-2">{tr('Nothing joins the record until you check what was read.', 'لا يُضاف شيء إلى السجل قبل أن تراجع ما قُرئ.')}</p>
      </Page>
    </>
  )
}

/** What was read, as values the person checks one by one. */
function valuesOf(x: Extraction): ReadValue[] {
  const seen = new Set<string>()  // a hospital record often lists the same medicine many times: show it once
  return ([
    ...(x.labs ?? []).filter((l) => l.value).map((l) => ({ id: uid(), kind: 'lab' as const, label: l.test_name, value: String(l.value), unit: l.unit ?? undefined, range: l.reference_range ?? undefined, flag: l.flag ?? null, page: l.page ?? 1, status: 'pending' as const })),
    ...(x.medications ?? []).map((m) => ({ id: uid(), kind: 'med' as const, label: m.name, value: [m.dosage, m.frequency].filter(Boolean).join(', '), page: m.page ?? 1, status: 'pending' as const })),
    ...(x.allergies ?? []).map((a) => ({ id: uid(), kind: 'allergy' as const, label: a.substance, value: a.reactions ?? '', page: 1, status: 'pending' as const })),
    ...(x.conditions ?? []).map((c) => ({ id: uid(), kind: 'condition' as const, label: c.name, value: '', page: 1, status: 'pending' as const })),
  ] as ReadValue[]).filter((v) => { const k = [v.kind, v.label, v.value, v.unit, v.range].join('|').toLowerCase(); if (seen.has(k)) return false; seen.add(k); return true })
}
type Extraction = { document_type?: string; organization?: string | null; report_date?: string | null; patient_name?: string | null; patient?: { name?: string | null } | null
  labs?: { test_name: string; value: string | null; unit?: string | null; reference_range?: string | null; flag?: string | null; page?: number | null }[]
  medications?: { name: string; dosage?: string | null; frequency?: string | null; page?: number | null }[]
  allergies?: { substance: string; reactions?: string | null }[]; conditions?: { name: string }[] }

/** The files of each job while the app is open, so a job can be sent again (after the access code, or back online). */
const jobFiles = new Map<string, FilePage[]>()

/** Send a waiting or failed job again: from memory, else from the page pictures kept on this phone. */
export async function retryJob(st: ReturnType<typeof useStore>, job: Job, lang: 'en' | 'ar', allow: { abroad?: boolean } = {}) {
  let pages = jobFiles.get(job.id)
  if (!pages) {
    const kept = await getPages('job:' + job.id)
    if (!kept || kept.kind !== 'images' || !kept.blobs.length) return false
    pages = kept.blobs.map((b, i) => ({ id: `${job.id}-${i}`, file: new File([b], `page-${i + 1}.jpg`, { type: b.type || 'image/jpeg' }), kind: 'photo', name: `page-${i + 1}.jpg`, previews: [], pages: 1, issue: null } as unknown as FilePage))
    jobFiles.set(job.id, pages)
  }
  st.set((o) => ({ ...o, jobs: o.jobs.map((j) => (j.id === job.id ? { ...j, stage: 'sending', progress: 0, error: undefined } : j)) }))
  await runJob(st, { ...job, stage: 'sending' }, pages, lang, allow)
  return true
}

/** Jobs waiting for a connection are sent when the phone is back online. */
export function useResumeJobs() {
  const st = useStore()
  const { s } = useSettings()
  const ref = useRef(st); ref.current = st
  useEffect(() => {
    if (!st.online || !st.code) return
    for (const j of ref.current.jobs) if (j.stage === 'waiting') void retryJob(ref.current, j, s.lang)
  }, [st.online, st.code, s.lang])
}

/** Reads in the background: offline waits, AI off saves without reading, no code offers the sample page. */
export async function runJob(st: ReturnType<typeof useStore>, job: Job, pages: FilePage[], lang: 'en' | 'ar', allow: { abroad?: boolean } = {}) {
  const patch = (p: Partial<Job>) => st.set((o) => ({ ...o, jobs: o.jobs.map((j) => (j.id === job.id ? { ...j, ...p } : j)) }))
  if (!st.consentOn('ai')) {
    const doc: Doc = { id: uid(), person: job.person, kind: job.kind, title: { en: job.title, ar: job.title }, source: { en: 'Added by you', ar: 'أضفته بنفسك' }, date: new Date().toISOString().slice(0, 10), pages: job.pages, origin: 'upload', added: new Date().toISOString(), values: [] }
    st.set((o) => ({ ...o, jobs: o.jobs.filter((j) => j.id !== job.id), docs: [doc, ...o.docs] }))
    return
  }
  if (!st.online) return patch({ stage: 'waiting' })
  if (!currentCode()) return patch({ stage: 'failed', error: 'needs-code' })
  const fd = new FormData()
  if (pages.length === 1) fd.append('file', pages[0].file); else pages.forEach((p) => fd.append('files', p.file))
  fd.append('include_raw_text', 'true')
  const consent = { store: st.consentOn('storage'), ai: true, abroad: allow.abroad || st.consentOn('abroad') }
  const r = await upload<Extraction>('/api/v1/ai/ingest-upload?profile=v1.1', { code: currentCode(), consent, form: fd }, (f) => patch({ progress: f, stage: f >= 1 ? 'reading' : 'sending' }))
  if (!r.ok) return patch({ stage: 'failed', error: r.error.kind === 'net' ? 'offline' : r.error.code === 'encrypted_document' ? 'locked' : r.error.code === 'ai_consent_required' ? 'needs-abroad' : 'service' })
  const x = r.data
  const values = valuesOf(x)
  if (!values.length) return patch({ stage: 'failed', error: 'unreadable' })
  patch({ stage: 'check', values, nameOnPaper: x.patient_name ?? x.patient?.name ?? undefined, date: x.report_date ?? undefined, org: x.organization ?? undefined })
  st.notify({ en: 'A document is ready to check', ar: 'مستند جاهز للمراجعة' }, { en: 'Open Medora to check it.', ar: 'افتح ميدورا لمراجعته.' }, 'check:' + job.id)
  void lang
}

/** The sample page, read by Medora's sample (no service needed), to show how checking works. */
export function sampleJob(person: string): Job {
  return { id: 'sample-' + uid(), person, kind: 'lab', title: 'Metabolic panel (sample page)', origin: 'upload', pages: 1, created: new Date().toISOString(), stage: 'check', progress: 1,
    values: SAMPLE_VALUES.map((v) => ({ ...v, id: uid(), status: 'pending' })), nameOnPaper: 'Nadia Al-Mansoor', date: '2026-12-14', org: 'City Diagnostics' }
}

// ---------------------------------------------------------------- job status and errors
export function JobScreen({ id }: { id: string }) {
  const { tr, lang } = useT()
  const nav = useNav()
  const st = useStore()
  const j = st.jobs.find((x) => x.id === id)
  // Reading finished while this screen is open: go straight to checking.
  useEffect(() => { if (j?.stage === 'check') nav.replace({ name: 'check', id }) }, [j?.stage])  // eslint-disable-line react-hooks/exhaustive-deps
  if (!j) return <><BackHeader label={tr('Back', 'رجوع')} /><Page><p className="text-body">{tr('This document is no longer being added.', 'لم يعد هذا المستند قيد الإضافة.')}</p></Page></>
  const remove = () => { st.set((o) => ({ ...o, jobs: o.jobs.filter((x) => x.id !== id) })); void dropPages('job:' + id); nav.back() }
  return (
    <>
      <BackHeader label={tr('Back', 'رجوع')} />
      <Page>
        <h1 className="text-h1 font-semibold">{j.title}</h1>
        {(j.stage === 'sending' || j.stage === 'reading') && (
          <>
            <Loading text={j.stage === 'sending' ? tr(`Uploading… ${Math.round(j.progress * 100)}%`, `جارٍ الرفع… ${Math.round(j.progress * 100)}%`) : tr('Reading. This takes about a minute.', 'جارٍ القراءة. يستغرق ذلك دقيقة تقريبًا.')} />
            <p className="text-body text-ink-2">{tr('You can leave this screen. A row on Home shows when it is ready.', 'يمكنك مغادرة هذه الشاشة. سيظهر سطر في الرئيسية عندما يصبح جاهزًا.')}</p>
          </>
        )}
        {j.stage === 'check' && <div className="mt-4"><Notice icon={Check} title={tr('Ready to check', 'جاهز للمراجعة')}>{tr('Check each value against the page before it joins the record.', 'راجع كل قيمة مقارنةً بالصفحة قبل إضافتها إلى السجل.')}</Notice><Button variant="primary" className="mt-4 w-full" onClick={() => nav.replace({ name: 'check', id: j.id })}>{tr('Check what was read', 'راجع ما قُرئ')}</Button></div>}
        {j.stage === 'waiting' && <div className="mt-4"><Notice icon={WifiOff} title={tr('Waiting for a connection', 'بانتظار الاتصال')}>{tr('It will send by itself when you are back online.', 'سيُرسل تلقائيًا عند عودة الاتصال.')}</Notice></div>}
        {j.stage === 'failed' && (
          <div className="mt-4">
            <FileError why={j.error ?? 'service'} onAllow={() => { st.setConsent('abroad', true, lang); void retryJob(st, j, lang, { abroad: true }) }} onCode={() => void retryJob(st, j, lang).then((ok) => { if (!ok) nav.openSheet('add') })} onRetry={() => {
              if (j.error === 'needs-abroad') { nav.setTab('home'); return }
              if (j.error === 'needs-code') { const sj = sampleJob(j.person); previews.set(sj.id, [SAMPLE_PAGE_IMAGE]); st.set((o) => ({ ...o, jobs: [...o.jobs.filter((x) => x.id !== id), sj] })); nav.replace({ name: 'check', id: sj.id }); return }
              nav.openSheet('add')
            }} />
          </div>
        )}
        <Button icon={Trash2} className="mt-4 w-full" onClick={remove}>{tr('Remove it', 'إزالته')}</Button>
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- check what was read
export function CheckRead({ id }: { id: string }) {
  const { tr, fmt, l } = useT()
  const nav = useNav()
  const st = useStore()
  const j = st.jobs.find((x) => x.id === id)
  const [edit, setEdit] = useState<string | null>(null)
  const [val, setVal] = useState('')
  const [nameOk, setNameOk] = useState(false)
  const [imgs, setImgs] = useState<string[]>(() => previews.get(id) ?? (id.startsWith('sample-') ? [SAMPLE_PAGE_IMAGE] : []))
  const [focus, setFocus] = useState<string | null>(() => st.jobs.find((x) => x.id === id)?.values?.find((v) => v.status === 'pending')?.id ?? null)
  const frame = useRef<HTMLDivElement>(null)
  const mark = useRef<HTMLSpanElement>(null)
  // The pinned page follows the line being checked.
  useEffect(() => { const f = frame.current, m = mark.current; if (f && m) f.scrollTo({ top: Math.max(0, m.offsetTop - f.clientHeight / 2 + m.offsetHeight / 2), behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }) }, [focus, imgs.length])
  useEffect(() => { if (!imgs.length) void getPages('job:' + id).then((p) => { if (p?.kind === 'images' && p.blobs.length) setImgs(p.blobs.map((b) => URL.createObjectURL(b))) }) }, [id, imgs.length])
  const person = st.people.find((p) => p.id === j?.person)
  if (!j || !j.values || !person) return <><BackHeader label={tr('Back', 'رجوع')} /><Page><p className="text-body">{tr('Nothing is waiting to be checked.', 'لا يوجد شيء بانتظار المراجعة.')}</p></Page></>
  const set = (vid: string, p: Partial<ReadValue>) => st.set((o) => ({ ...o, jobs: o.jobs.map((x) => (x.id === id ? { ...x, values: x.values!.map((v) => (v.id === vid ? { ...v, ...p } : v)) } : x)) }))
  const pending = j.values.filter((v) => v.status === 'pending').length
  const nameMismatch = j.nameOnPaper && !sameName(j.nameOnPaper, person.name.en) && !sameName(j.nameOnPaper, person.name.ar) && !nameOk
  const short = l(person.short)
  const save = () => {
    const doc: Doc = { id: uid(), person: j.person, kind: j.kind, title: { en: j.title, ar: j.title }, source: { en: j.org ?? 'Added by you', ar: j.org ?? 'أضفته بنفسك' }, date: j.date ?? new Date().toISOString().slice(0, 10), pages: j.pages, origin: j.origin, added: new Date().toISOString(), values: j.values, pagesKey: 'job:' + j.id, hash: j.hash, sampleImage: id.startsWith('sample-') ? SAMPLE_PAGE_IMAGE : undefined }
    const before = st.jobs
    st.set((o) => ({
      ...o, jobs: o.jobs.filter((x) => x.id !== id), docs: [doc, ...o.docs],
      meds: [...o.meds, ...j.values!.filter((v) => v.kind === 'med' && v.status !== 'removed').map((v) => ({ id: uid(), person: j.person, name: v.label, dose: v.value, doc: doc.id, by: 'doctor' as const, date: doc.date, history: [{ at: doc.date, what: { en: 'From a document you added', ar: 'من مستند أضفته' } }] }))],
      allergies: [...o.allergies, ...j.values!.filter((v) => v.kind === 'allergy' && v.status !== 'removed').map((v) => ({ id: uid(), person: j.person, name: v.label, reaction: v.value, doc: doc.id, by: 'doc' as const }))],
      conditions: [...o.conditions, ...j.values!.filter((v) => v.kind === 'condition' && v.status !== 'removed').map((v) => ({ id: uid(), person: j.person, name: v.label, doc: doc.id, by: 'doc' as const }))],
    }))
    nav.setTab('records', { name: 'doc', id: doc.id })
    nav.showToast(tr(`Saved to ${short}'s record`, `حُفظ في سجل ${short}`), () => st.set((o) => ({ ...o, docs: o.docs.filter((d) => d.id !== doc.id), meds: o.meds.filter((m) => m.doc !== doc.id), allergies: o.allergies.filter((a) => a.doc !== doc.id), conditions: o.conditions.filter((c) => c.doc !== doc.id), jobs: before })))
  }
  const kindLabel = { lab: tr('Result', 'نتيجة'), med: tr('Medicine', 'دواء'), allergy: tr('Allergy', 'حساسية'), condition: tr('Condition', 'حالة صحية') }
  const box = j.values.find((v) => v.id === focus)?.box
  return (
    <>
      <BackHeader label={tr('Back', 'رجوع')} />
      <Page>
        <h1 className="text-h1 font-semibold">{tr('Check what was read', 'راجع ما قُرئ')}</h1>
        <p className="mt-1 text-body text-ink-2">{j.origin === 'hospital'
          ? tr(`From ${j.org ?? 'the hospital'}’s own record, read by code, not by AI. Nothing joins ${short}'s record until you save.`, `من سجل ${j.org ?? 'المستشفى'} نفسه، قرأه البرنامج وليس الذكاء الاصطناعي. لا يُضاف شيء إلى سجل ${short} قبل الحفظ.`)
          : tr(`Compare each line with the page. Nothing joins ${short}'s record until you save.`, `قارن كل سطر بالصفحة. لا يُضاف شيء إلى سجل ${short} قبل الحفظ.`)}</p>
        {j.origin === 'hospital' && j.values!.some((v) => v.status === 'pending') && (
          <Button className="mt-4 w-full" icon={Check} onClick={() => st.set((o) => ({ ...o, jobs: o.jobs.map((x) => (x.id === id ? { ...x, values: x.values!.map((v) => (v.status === 'pending' ? { ...v, status: 'ok' } : v)) } : x)) }))}>{tr('All look right', 'كلها صحيحة')}</Button>
        )}
        {nameMismatch && (
          <div className="mt-4"><Notice tone="warn" icon={UserRound} title={tr(`The paper says “${j.nameOnPaper}”`, `مكتوب في الورقة «${j.nameOnPaper}»`)}>
            {tr(`This is ${short}'s record. Is the document for ${short}?`, `هذا سجل ${short}. هل المستند يخص ${short}؟`)}
            <div className="mt-3 flex flex-wrap gap-2"><Button onClick={() => setNameOk(true)}>{tr(`Yes, it is for ${short}`, `نعم، يخص ${short}`)}</Button><Button onClick={() => nav.openSheet('person')}>{tr('Choose another person', 'اختيار شخص آخر')}</Button></div>
          </Notice></div>
        )}
        {imgs[0] && (
          <div ref={frame} tabIndex={0} className="sticky top-[calc(52px+max(8px,var(--sat)))] z-10 mt-4 max-h-[36vh] overflow-y-auto rounded-card border border-line bg-card" aria-label={tr('The real page', 'الصفحة الحقيقية')}>
            <div className="relative">
              <img src={imgs[0]} alt={tr('Page 1 of the document', 'الصفحة 1 من المستند')} className="block w-full" />
              {box && <span ref={mark} aria-hidden className="absolute rounded border-[3px] border-mark bg-chart/20" style={{ left: `${box[0]}%`, top: `${box[1]}%`, width: `${box[2]}%`, height: `${box[3]}%` }} />}
            </div>
          </div>
        )}
        <SectionHead title={pending ? tr(`${pending} left to check`, `بقي ${fmt.int(pending)} للمراجعة`) : tr('All checked', 'تمت مراجعة الكل')} />
        <ul className="space-y-3">
          {j.values.map((v) => (
            <li key={v.id} className={cx('rounded-card border bg-card px-4 py-3.5', focus === v.id ? 'border-mark' : 'border-line', v.status === 'removed' && 'opacity-60')}>
              <button type="button" onClick={() => setFocus(v.id)} className="block w-full text-start">
                <span className="block text-meta text-ink-2">{kindLabel[v.kind]} · {tr(`page ${v.page}`, `صفحة ${fmt.int(v.page)}`)}{v.box && ` · ${tr('show on the page', 'إظهار في الصفحة')}`}</span>
                <bdi dir="ltr" className={cx('block text-lead font-semibold', v.status === 'removed' && 'line-through')}>{v.label}{v.value && `: ${v.value}${v.unit ? ' ' + v.unit : ''}`}</bdi>
                {v.range && <span className="block text-meta text-ink-2">{tr('Range', 'النطاق')}: <bdi dir="ltr">{v.range}</bdi></span>}
                {v.flag && <span className="block text-meta font-semibold">{tr('Printed flag', 'العلامة المطبوعة')}: <bdi dir="ltr">{v.flag}</bdi></span>}
                {v.original && <span className="block text-meta text-ink-2">{tr('Medora read', 'قرأ ميدورا')}: <bdi dir="ltr">{v.original}</bdi></span>}
              </button>
              {edit === v.id ? (
                <div>
                  <Field label={tr('The value printed on the page', 'القيمة المطبوعة في الصفحة')} value={val} onChange={setVal} dir="ltr" inputMode="text" />
                  <div className="mt-3 flex gap-2"><Button variant="primary" className="flex-1" onClick={() => { set(v.id, { value: val.trim(), original: v.original ?? v.value, status: 'fixed' }); setEdit(null) }}>{tr('Save the fix', 'حفظ التصحيح')}</Button><Button className="flex-1" onClick={() => setEdit(null)}>{tr('Cancel', 'إلغاء')}</Button></div>
                </div>
              ) : (
                <div className="mt-2 flex flex-wrap items-center gap-2">
                  {v.status === 'pending' ? (
                    <>
                      <Button icon={Check} onClick={() => { set(v.id, { status: 'ok' }); setFocus(j.values!.find((x) => x.status === 'pending' && x.id !== v.id)?.id ?? null) }}>{tr('Looks right', 'صحيح')}</Button>
                      <Button icon={Pencil} onClick={() => { setEdit(v.id); setVal(v.value) }}>{tr('Fix', 'تصحيح')}</Button>
                      <Button icon={Trash2} onClick={() => set(v.id, { status: 'removed' })}>{tr('Remove', 'إزالة')}</Button>
                    </>
                  ) : (
                    <>
                      <span className="inline-flex items-center gap-1.5 text-body font-semibold">{v.status === 'removed' ? <Trash2 aria-hidden size={18} /> : <Check aria-hidden size={18} />}{v.status === 'ok' ? tr('Looks right', 'صحيح') : v.status === 'fixed' ? tr('Fixed', 'صُحّح') : tr('Removed', 'أُزيل')}</span>
                      <Button icon={Undo2} variant="quiet" onClick={() => set(v.id, { status: 'pending', value: v.original ?? v.value, original: undefined })}>{tr('Change', 'تغيير')}</Button>
                    </>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
        <div className="mt-6">
          <Button variant="primary" className="w-full" disabled={pending > 0 || Boolean(nameMismatch)} onClick={save}>{tr(`Save to ${short}'s record`, `حفظ في سجل ${short}`)}</Button>
          {pending > 0 && <p className="mt-2 text-center text-meta font-semibold">{tr(`${pending} left to check`, `بقي ${fmt.int(pending)} للمراجعة`)}</p>}
        </div>
      </Page>
    </>
  )
}
const sameName = (a: string, b: string) => { const n = (x: string) => x.toLowerCase().replace(/[^a-z؀-ۿ]/g, ''); return n(a).includes(n(b).slice(0, 5)) || n(b).includes(n(a).slice(0, 5)) }

// ---------------------------------------------------------------- link
function LinkAdd() {
  const { tr } = useT()
  const nav = useNav()
  const st = useStore()
  const { p } = usePerson()
  const [v, setV] = useState('')
  const [res, setRes] = useState<ReturnType<typeof classifyLink> | null>(null)
  const [busy, setBusy] = useState(false)
  const go = async () => {
    const c = classifyLink(v); setRes(c)
    if (c.kind !== 'health' && c.kind !== 'file') return
    if (!currentCode()) { setRes({ kind: 'other', host: '__code' }); return }
    setBusy(true)
    const r = c.kind === 'health'
      ? await api<Extraction>('/api/v1/ai/ingest-health-link?profile=v1.1', { code: currentCode(), form: (() => { const f = new FormData(); f.append('link', c.link); return f })() })
      : await api<Extraction>('/api/v1/ai/ingest-document', { code: currentCode(), json: { file_url: c.url, include_raw_text: true, profile: 'v1.1' } })
    setBusy(false)
    if (!r.ok) { setRes({ kind: 'other', host: '__fail' }); return }
    const job: Job = { id: uid(), person: p.id, kind: 'lab', title: tr('Document from a link', 'مستند من رابط'), origin: 'link', pages: 1, created: new Date().toISOString(), stage: 'check', progress: 1,
      values: (r.data.labs ?? []).filter((l) => l.value).map((l) => ({ id: uid(), kind: 'lab', label: l.test_name, value: String(l.value), unit: l.unit ?? undefined, range: l.reference_range ?? undefined, flag: l.flag ?? null, page: l.page ?? 1, status: 'pending' })), date: r.data.report_date ?? undefined, org: r.data.organization ?? undefined }
    st.set((o) => ({ ...o, jobs: [...o.jobs, job] }))
    nav.replace({ name: 'check', id: job.id })
  }
  return (
    <>
      <BackHeader label={tr('Paste a link', 'لصق رابط')} />
      <Page>
        <ForBar />
        <h1 className="text-h1 font-semibold">{tr('Paste the results link', 'الصق رابط النتائج')}</h1>
        <p className="mt-1 text-body text-ink-2">{tr('The link your lab or clinic sent by message or email. Medora never asks for that site’s password.', 'الرابط الذي أرسله المختبر أو العيادة برسالة أو بريد. لا يطلب ميدورا كلمة مرور ذلك الموقع أبدًا.')}</p>
        <Field label={tr('Link', 'الرابط')} value={v} onChange={(x) => { setV(x); setRes(null) }} dir="ltr" inputMode="text" placeholder="https://" />
        {res?.kind === 'login' && <div className="mt-4"><Notice tone="warn" icon={Lock} title={tr('This site needs you to sign in', 'هذا الموقع يتطلب تسجيل الدخول')}>{tr('Sign in on that site yourself, download the PDF there, then add it here with “PDF or file”.', 'سجّل الدخول في ذلك الموقع بنفسك، ونزّل ملف PDF منه، ثم أضفه هنا من «ملف PDF أو غيره».')}<Button className="mt-3 w-full" onClick={() => nav.replace({ name: 'add', id: 'file' })}>{tr('Add the PDF', 'إضافة ملف PDF')}</Button></Notice></div>}
        {res?.kind === 'other' && <div className="mt-4"><Notice tone="warn" icon={TriangleAlert} title={res.host === '__code' ? tr('Reading is not set up in this test build', 'القراءة غير مفعّلة في نسخة التجربة هذه') : res.host === '__fail' ? tr("Medora couldn't open the link", 'تعذّر على ميدورا فتح الرابط') : tr("Medora doesn't open this kind of link", 'لا يفتح ميدورا هذا النوع من الروابط')}>{tr('Download the document there, then add it with “PDF or file”.', 'نزّل المستند من هناك، ثم أضفه من «ملف PDF أو غيره».')}</Notice></div>}
        {(res?.kind === 'insecure' || res?.kind === 'not-link') && <div className="mt-4"><Notice tone="err" title={tr('This is not a safe link', 'هذا ليس رابطًا آمنًا')}>{tr('Medora only opens links that start with https://.', 'يفتح ميدورا فقط الروابط التي تبدأ بـ https://.')}</Notice></div>}
        {busy ? <Loading text={tr('Opening the link…', 'جارٍ فتح الرابط…')} /> : <Button variant="primary" className="mt-6 w-full" disabled={!v.trim()} onClick={go}>{tr('Get the document', 'جلب المستند')}</Button>}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- hospital
const PORTALS = [
  { id: 'epic', name: 'Epic MyChart', sub: { en: 'Hospitals and clinics that use Epic', ar: 'المستشفيات والعيادات التي تستخدم Epic' } },
  { id: 'oracle', name: 'Oracle Health', sub: { en: 'Hospitals that use Oracle Health (Cerner)', ar: 'المستشفيات التي تستخدم Oracle Health (Cerner)' } },
  { id: 'athena', name: 'athenahealth', sub: { en: 'Clinics that use athenahealth', ar: 'العيادات التي تستخدم athenahealth' } },
  // Test build only: the public SMART sandbox, with made-up patients. It signs in for real, so the whole path can be tried.
  { id: 'test-smart', name: 'SMART test hospital', sub: { en: 'Made-up patients, for trying the connection', ar: 'مرضى غير حقيقيين، لتجربة الربط' } },
]
const TYPE_KIND: Record<string, DocKind> = { laboratory_report: 'lab', prescription: 'prescription', radiology_report: 'imaging' }
type Linked = { status: 'waiting' | 'done' | 'error'; error?: string; provider?: string; documents?: { document_id: string; label: string; extraction: Extraction }[] }
function Hospital() {
  const { tr, l, fmt } = useT()
  const nav = useNav()
  const [q, setQ] = useState('')
  const [pick, setPick] = useState<string | null>(null)
  const [share, setShare] = useState({ labs: true, meds: true, visits: true, allergies: true })
  const [stage, setStage] = useState<'list' | 'choose' | 'blocked' | 'needs-code' | 'syncing' | 'synced' | 'failed' | 'expired'>(() => (previewQuery.get('hosp') as never) || 'list')
  const st = useStore()
  const { p: person } = usePerson()
  const [got, setGot] = useState<{ n: number; why?: string }>({ n: 3 })
  const alive = useRef(true)
  useEffect(() => { alive.current = true; return () => { alive.current = false } }, [])
  /** The SMART test hospital: sign in on its page in a new window, then wait for the records to arrive. */
  const connect = async () => {
    if (!currentCode()) return setStage('needs-code')
    const win = window.open('about:blank', '_blank')  // opened now, inside the tap, so the phone does not block it
    const r = await api<{ authorize_url: string; state: string }>('/demo/connect/start', { code: currentCode(), json: { provider_id: 'test-smart' } })
    if (!r.ok) { win?.close(); setGot({ n: 0, why: r.error.message ?? undefined }); return setStage('failed') }
    if (win) win.location.href = r.data.authorize_url; else location.assign(r.data.authorize_url)
    setStage('syncing')
    let gone = 0  // "not found" also happens for a moment while the hospital's answer is being read: give up only after a few
    for (let i = 0; i < 200 && alive.current; i++) {
      await new Promise((ok) => setTimeout(ok, 3000))
      const res = await api<Linked>('/demo/connect/result', { code: currentCode(), json: { state: r.data.state } })
      if (!res.ok) { if (res.error.status === 404 && ++gone >= 4) { setGot({ n: 0 }); return setStage('failed') } continue }
      gone = 0
      if (res.data.status === 'waiting') continue
      if (res.data.status === 'error') { setGot({ n: 0, why: res.data.error }); return setStage('failed') }
      const now = new Date().toISOString()
      const jobs: Job[] = (res.data.documents ?? []).map((d) => {
        const values = valuesOf(d.extraction)
        const job: Job = { id: uid(), person: person.id, kind: TYPE_KIND[d.extraction.document_type ?? ''] ?? 'other', title: d.label, origin: 'hospital', pages: 1, created: now, stage: 'check', progress: 1, values, date: d.extraction.report_date ?? undefined, org: res.data.provider }
        return job
      }).filter((j) => j.values!.length)
      st.set((o) => ({ ...o, jobs: [...o.jobs, ...jobs] }))
      setGot({ n: jobs.length })
      return setStage('synced')
    }
  }
  const list = PORTALS.filter((x) => !q || x.name.toLowerCase().includes(q.toLowerCase()))
  const portal = PORTALS.find((x) => x.id === pick) ?? PORTALS[0]
  return (
    <>
      <BackHeader label={tr('Connect a hospital', 'ربط مستشفى')} />
      <Page>
        <ForBar />
        {stage === 'list' && (
          <>
            <h1 className="text-h1 font-semibold">{tr('Which patient portal does your hospital use?', 'ما بوابة المرضى التي يستخدمها مستشفاك؟')}</h1>
            <p className="mt-1 text-body text-ink-2">{tr('Medora connects only to these portals, in the United States. You sign in on the hospital’s own page; Medora never sees your password.', 'يتصل ميدورا بهذه البوابات فقط، في الولايات المتحدة. تسجّل الدخول في صفحة المستشفى نفسه، ولا يرى ميدورا كلمة مرورك أبدًا.')}</p>
            <Field label={tr('Search', 'بحث')} value={q} onChange={setQ} />
            {list.length ? <RowGroup className="mt-4">{list.map((x) => <Row key={x.id} title={<bdi dir="ltr">{x.name}</bdi>} meta={l(x.sub)} onClick={() => { setPick(x.id); setStage('choose') }} />)}</RowGroup>
              : <p className="mt-4 text-body">{tr('No portal matches. Ask your hospital for a PDF and add it as a file.', 'لا توجد بوابة مطابقة. اطلب من المستشفى ملف PDF وأضفه كملف.')}</p>}
          </>
        )}
        {stage === 'choose' && (
          <>
            <h1 className="text-h1 font-semibold">{tr('What should come to Medora?', 'ما الذي يُنقل إلى ميدورا؟')}</h1>
            <Card className="mt-4 px-4 py-2">
              {(['labs', 'meds', 'visits', 'allergies'] as const).map((k) => (
                <Tick key={k} on={share[k]} onChange={(v) => setShare({ ...share, [k]: v })} label={{ labs: tr('Lab results', 'نتائج التحاليل'), meds: tr('Medicines', 'الأدوية'), visits: tr('Visit summaries', 'ملخصات الزيارات'), allergies: tr('Allergies and conditions', 'الحساسية والحالات') }[k]} />
              ))}
            </Card>
            <p className="mt-3 text-meta text-ink-2">{tr('Everything that arrives waits for your check, like any document.', 'كل ما يصل ينتظر مراجعتك، مثل أي مستند.')}</p>
            <Button variant="primary" className="mt-6 w-full" onClick={() => (portal.id === 'test-smart' ? void connect() : setStage('blocked'))}>{tr(`Sign in on ${portal.name}`, `تسجيل الدخول في ${portal.name}`)}</Button>
          </>
        )}
        {!['list', 'choose'].includes(stage) && <h1 className="sr-only">{portal.name}</h1>}
        {stage === 'blocked' && <Notice tone="warn" icon={TriangleAlert} title={tr('Not available in this test build', 'غير متاح في نسخة التجربة هذه')}>{tr(`Medora is not yet registered with ${portal.name}, so its sign-in page can't open. Ask the hospital for a PDF and add it as a file.`, `لم يُسجَّل ميدورا بعد لدى ${portal.name}، لذلك لا تفتح صفحة تسجيل الدخول. اطلب من المستشفى ملف PDF وأضفه كملف.`)}<Button className="mt-3 w-full" onClick={() => nav.replace({ name: 'add', id: 'file' })}>{tr('Add a PDF instead', 'إضافة ملف PDF بدلًا من ذلك')}</Button></Notice>}
        {stage === 'needs-code' && <CodeBox onSaved={() => setStage('choose')} />}
        {stage === 'syncing' && <Loading text={tr('Getting your records for the first time. This can take a few minutes.', 'جارٍ جلب سجلاتك لأول مرة. قد يستغرق ذلك بضع دقائق.')} />}
        {stage === 'synced' && <Notice icon={Check} title={tr(`Connected to ${portal.name}`, `متصل بـ ${portal.name}`)}>{got.n === 1 ? tr(`Updated today. 1 document is waiting for your check on Home.`, `تم التحديث اليوم. مستند واحد بانتظار مراجعتك في الرئيسية.`) : tr(`Updated today. ${got.n} documents are waiting for your check on Home.`, `تم التحديث اليوم. ${fmt.int(got.n)} مستندات بانتظار مراجعتك في الرئيسية.`)}<Button variant="primary" className="mt-3 w-full" onClick={() => nav.setTab('home')}>{tr('Go to Home', 'الذهاب إلى الرئيسية')}</Button><Button className="mt-3 w-full" onClick={() => setStage('list')}>{tr('Disconnect', 'قطع الاتصال')}</Button></Notice>}
        {stage === 'failed' && <Notice tone="err" icon={RotateCw} title={tr('The update didn’t finish', 'لم يكتمل التحديث')}>{got.why ? <bdi dir="auto" className="block">{got.why}</bdi> : tr('Nothing was lost. Try again later.', 'لم يُفقد شيء. أعد المحاولة لاحقًا.')}<Button className="mt-3 w-full" onClick={() => (portal.id === 'test-smart' ? setStage('choose') : setStage('syncing'))}>{tr('Try again', 'أعد المحاولة')}</Button></Notice>}
        {stage === 'expired' && <Notice tone="warn" icon={Lock} title={tr('Access has ended', 'انتهت صلاحية الوصول')}>{tr('The hospital asks you to sign in again every few months. Your saved records stay.', 'يطلب المستشفى تسجيل الدخول مجددًا كل بضعة أشهر. تبقى سجلاتك المحفوظة.')}<Button className="mt-3 w-full" onClick={() => setStage('choose')}>{tr('Sign in again', 'تسجيل الدخول مجددًا')}</Button></Notice>}
      </Page>
    </>
  )
}

// ---------------------------------------------------------------- shared into Medora (Android share target)
export function useSharedFiles() {
  const nav = useNav()
  useEffect(() => {
    const url = new URL(location.href)
    if (!url.searchParams.has('shared')) return
    url.searchParams.delete('shared'); history.replaceState(null, '', url)
    void (async () => {
      if (!('caches' in window)) return
      const cache = await caches.open('medora-share'); const keys = await cache.keys(); const files: File[] = []
      for (const k of keys) { const r = await cache.match(k); await cache.delete(k); if (!r || new URL(k.url).pathname.startsWith('/shared/link')) continue; files.push(new File([await r.blob()], decodeURIComponent(r.headers.get('x-name') || 'shared'), { type: r.headers.get('content-type') || '' })) }
      await caches.delete('medora-share')
      const pages: FilePage[] = []
      for (const f of files) { const p = await readFile(f); if ('file' in p) pages.push(p) }
      if (pages.length) { draft.pages = pages; draft.source = 'shared'; nav.go({ name: 'add-review' }) }
    })()
  }, [nav])
}
export { Hospital }
