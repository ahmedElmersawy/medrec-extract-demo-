import { createContext, useContext, useEffect, useLayoutEffect, useMemo, useState, type ReactNode } from 'react'
import type { L } from './data'
import { previewQuery, PREVIEW } from './lib/preview'

export type Lang = 'en' | 'ar'
export type Numerals = 'western' | 'arabic'
export type TextSize = 'default' | 'large' | 'larger' | 'largest'
export type Theme = 'system' | 'light' | 'dark'
export type Settings = { lang: Lang; numerals: Numerals; textSize: TextSize; bold: boolean; person: string; theme: Theme }

export const SCALE: Record<TextSize, number> = { default: 1, large: 1.12, larger: 1.25, largest: 1.4 }
const KEY = 'medora.v8'
const DEFAULTS: Settings = { lang: 'en', numerals: 'western', textSize: 'default', bold: false, person: 'nadia', theme: 'system' }

function load(): Settings {
  let s = { ...DEFAULTS }
  try { s = { ...s, ...JSON.parse(localStorage.getItem(KEY) || '{}') } } catch { /* keep defaults */ }
  // Test and preview links: ?lang=ar&size=largest&bold=1&person=ahmed&digits=arabic
  const q = previewQuery
  if (q.get('lang') === 'ar' || q.get('lang') === 'en') s.lang = q.get('lang') as Lang
  if (q.get('size') && q.get('size')! in SCALE) s.textSize = q.get('size') as TextSize
  if (q.get('bold')) s.bold = q.get('bold') === '1'
  if (q.get('digits') === 'arabic' || q.get('digits') === 'western') s.numerals = q.get('digits') as Numerals
  if (q.get('person')) s.person = q.get('person')!
  const th = q.get('theme')
  if (th === 'light' || th === 'dark' || th === 'system') s.theme = th
  return s
}

type Ctx = { s: Settings; set: (p: Partial<Settings>) => void }
const SettingsCtx = createContext<Ctx>(null!)

export function SettingsProvider({ children }: { children: ReactNode }) {
  const [s, setS] = useState(load)
  const dark = useSystemDark()
  useLayoutEffect(() => {
    if (!PREVIEW) localStorage.setItem(KEY, JSON.stringify(s))
    const h = document.documentElement
    h.lang = s.lang; h.dir = s.lang === 'ar' ? 'rtl' : 'ltr'
    h.style.setProperty('--scale', String(SCALE[s.textSize]))
    h.dataset.bold = s.bold ? '1' : '0'
    applyTheme(s.theme === 'system' ? (dark ? 'dark' : 'light') : s.theme)
  }, [s, dark])
  return <SettingsCtx.Provider value={{ s, set: (p) => setS((o) => ({ ...o, ...p })) }}>{children}</SettingsCtx.Provider>
}
export const useSettings = () => useContext(SettingsCtx)

/** True while the phone itself is in dark mode. */
const DARK_MQ = typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: dark)') : null
function useSystemDark() {
  const mq = DARK_MQ
  const [dark, setDark] = useState(() => !!mq?.matches)
  useEffect(() => {
    if (!mq) return
    const on = (e: MediaQueryListEvent) => setDark(e.matches)
    mq.addEventListener('change', on)
    return () => mq.removeEventListener('change', on)
  }, [mq])
  return dark
}

/** Sets the colours for light or dark, the browser bar colour, and tells the desktop phone frame (frame.ts). */
function applyTheme(t: 'light' | 'dark') {
  const h = document.documentElement
  h.dataset.theme = t
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', t === 'dark' ? '#2C2C2E' : '#F7FAFA')
  try { if (window.parent !== window) window.parent.document.documentElement.dataset.appTheme = t } catch { /* not the frame */ }
}

// ---------------------------------------------------------------- text
const en = {
  appName: 'Medora',
  tabHome: 'Home', tabRecords: 'Records', tabAdd: 'Add', tabVisits: 'Visits', tabAsk: 'Ask',
  yourRecord: 'Your record', recordOf: (n: string) => `${n}'s record`,
  viewing: (n: string) => `You're viewing ${n}'s record`, switchP: 'Switch',
  whoseRecord: 'Whose record?', you: 'You', daughter: 'Daughter', father: 'Father', open: 'Open',
  addFamily: 'Add a family member', close: 'Close', back: 'Back',
  notifications: 'Notifications', unreadN: (n: string) => `${n} unread`, profile: 'Profile and settings',
  changePerson: (n: string) => `Change person. Open now: ${n}`,

  nextVisit: 'Next visit',
  nextVisitBody: (self: boolean, n: string) => self ? 'A 1-page summary of your results, medicines and allergies, to show the doctor.' : `A 1-page summary of ${n}'s results, medicines and allergies, to show the doctor.`,
  prepareSummary: 'Prepare a 1-page summary', shareTitle: 'Medical Share & Packet',
  attention: 'Needs your attention',
  visitNoteFrom: (dr: string) => `Visit note from ${dr}`,
  notInRecordYet: 'Not in the record until you check it',
  needsCheck: 'Needs your check',
  rxCovers: (med: string, d: string) => `${med} prescription covers until ${d}`,
  rxCoversFrom: (d: string, days: string) => `From the prescription of ${d}: ${days} days`,
  allergies: 'Allergies', allergyLine: (a: string, r: string) => `${a} · ${r}`,
  fromDoc: (doc: string, d: string) => `From: ${doc}, ${d}`,
  recordVisit: 'Record a visit', recordHint: 'Everyone in the room is asked to agree first.',
  latestResults: 'Latest results', seeAllResults: 'See all results',
  recentDocs: 'Recent documents', viewAll: 'View all',
  emptyHome: (self: boolean, n: string) => self ? "There's nothing in your record yet." : `There's nothing in ${n}'s record yet.`,
  emptyHint: 'Add a lab result, prescription or visit summary to start.',
  addDoc: 'Add a document',

  segTimeline: 'Timeline', segMeds: 'Medicines', segLabs: 'Lab results',
  summaryLabel: 'Plain-language summary',
  aiNote: "Written by Medora's AI from this report. Check it against the page.",
  panelTitle: (d: string) => `Metabolic panel · ${d}`,
  source: (lab: string, p: string) => `Source: ${lab} · page ${p}`,
  openReport: 'Open the report',
  trendTitle: (n: string) => `${n} over 6 months`,
  lower: (d: string, when: string, v: string) => `${d} lower than ${when} (${v})`,
  higher: (d: string, when: string, v: string) => `${d} higher than ${when} (${v})`,
  same: (when: string) => `The same as ${when}`,
  inMonth: (m: string) => `in ${m}`, onDate: (d: string) => `on ${d}`,
  bandNote: (r: string) => `Shaded: the lab's range, ${r}`,
  resultsOn: (d: string) => `Results · ${d}`, resultsN: (n: string) => `${n} results`,
  labRange: "Lab's range",
  above: "Above the lab's range", within: "Within the lab's range", below: "Below the lab's range",
  critical: 'Contact your doctor today',
  printedFlag: (f: string) => `The lab printed: ${f}`,
  chartLabel: (n: string, pts: string) => `${n} results: ${pts}`,

  changeSince: 'Change since last time',
  noEarlier: (self: boolean, n: string) => self ? 'No earlier result in your record.' : `No earlier result in ${n}'s record.`,
  measures: 'What this test measures', measuresSource: (s: string) => `About this test: ${s}, U.S. National Library of Medicine`,
  whereFrom: 'Where this comes from', printedLine: 'The printed line',
  addQ: 'Add to my questions', inQ: 'In your questions',
  addedQ: (dr: string, d: string) => `Added to your questions for ${dr}, ${d}`,
  removedQ: 'Removed from your questions', undo: 'Undo',

  medsCount: (self: boolean, total: string, rx: string, mine: string, n: string) =>
    `${total} medicines: ${rx} prescribed, ${mine} added by ${self ? 'you' : n}`,
  printedOnRx: (p: string) => `Printed on the prescription: ${p}`,
  addedBy: (self: boolean, n: string) => self ? 'Added by you' : `Added by ${n}`,
  rxBy: (dr: string, d: string) => `${dr} · ${d}`,
  supply: (end: string, days: string, start: string) => `The prescription covers until ${end} (${days} days from ${start})`,

  searchRecords: 'Search your records', recordsN: (n: string) => `${n} records`,
  fAll: 'All', fLab: 'Lab results', fRx: 'Prescriptions', fVisit: 'Visits', fImaging: 'Imaging', fEcg: 'ECG', fOther: 'Other',
  noMatch: (q: string) => `Nothing in the record matches “${q}”.`, clearSearch: 'Clear the search',
  kind: { lab: 'Lab result', prescription: 'Prescription', visit: 'Visit summary', discharge: 'Hospital discharge summary', imaging: 'Imaging', ecg: 'ECG (heart tracing)', other: 'Other' } as Record<string, string>,

  addTitle: 'Add to the record', forP: (n: string) => `For: ${n}`, change: 'Change',
  srcScan: 'Scan paper pages', srcScanSub: 'Many pages become one document',
  srcPhoto: 'Photo from your phone', srcPhotoSub: 'A picture you already took',
  srcFile: 'PDF or file', srcFileSub: 'From Files, Drive or an email',
  srcLink: 'Paste a link', srcLinkSub: 'A results link from a lab or clinic',
  srcHospital: 'Connect a hospital', srcHospitalSub: 'Epic, Oracle Health or athenahealth portals',

  later: (n: string) => `This screen is built in stage ${n} of the plan. Nothing here yet.`,
  laterTitle: {
    recording: 'Record a visit', visitNote: 'Visit note', brief: 'Medical Share & Packet', notifications: 'Notifications',
    settings: 'Profile and settings', document: 'Document', addSource: 'Add a document', family: 'Add a family member',
    visits: 'Visits', ask: 'Ask',
  } as Record<string, string>,
}
type Strings = typeof en

const ar: Strings = {
  appName: 'ميدورا',
  tabHome: 'الرئيسية', tabRecords: 'السجلات', tabAdd: 'أضف', tabVisits: 'الزيارات', tabAsk: 'اسأل',
  yourRecord: 'سجلك', recordOf: (n) => `سجل ${n}`,
  viewing: (n) => `أنت تعرض سجل ${n}`, switchP: 'تبديل',
  whoseRecord: 'سجل من؟', you: 'أنت', daughter: 'الابنة', father: 'الأب', open: 'مفتوح',
  addFamily: 'إضافة فرد من العائلة', close: 'إغلاق', back: 'رجوع',
  notifications: 'الإشعارات', unreadN: (n) => `${n} غير مقروءة`, profile: 'الملف الشخصي والإعدادات',
  changePerson: (n) => `تغيير الشخص. المفتوح الآن: ${n}`,

  nextVisit: 'الزيارة القادمة',
  nextVisitBody: (self, n) => self ? 'ملخص من صفحة واحدة لنتائجك وأدويتك وحساسيتك، لعرضه على الطبيب.' : `ملخص من صفحة واحدة للنتائج والأدوية والحساسية في سجل ${n}، لعرضه على الطبيب.`,
  prepareSummary: 'إعداد ملخص من صفحة واحدة', shareTitle: 'المشاركة الطبية والملف الكامل',
  attention: 'يحتاج إلى انتباهك',
  visitNoteFrom: (dr) => `ملاحظة زيارة ${dr}`,
  notInRecordYet: 'لا تُضاف إلى السجل قبل مراجعتك',
  needsCheck: 'تحتاج مراجعتك',
  rxCovers: (med, d) => `وصفة ${med} تكفي حتى ${d}`,
  rxCoversFrom: (d, days) => `حسب وصفة ${d}: ${days} يومًا`,
  allergies: 'الحساسية', allergyLine: (a, r) => `${a} · ${r}`,
  fromDoc: (doc, d) => `المصدر: ${doc}، ${d}`,
  recordVisit: 'تسجيل زيارة', recordHint: 'تُطلب أولًا موافقة كل الحاضرين.',
  latestResults: 'أحدث النتائج', seeAllResults: 'كل النتائج',
  recentDocs: 'أحدث المستندات', viewAll: 'عرض الكل',
  emptyHome: (self, n) => self ? 'لا يوجد شيء في سجلك بعد.' : `لا يوجد شيء في سجل ${n} بعد.`,
  emptyHint: 'يمكنك البدء بإضافة نتيجة تحليل أو وصفة أو ملخص زيارة.',
  addDoc: 'إضافة مستند',

  segTimeline: 'الجدول الزمني', segMeds: 'الأدوية', segLabs: 'التحاليل',
  summaryLabel: 'ملخص بلغة بسيطة',
  aiNote: 'كتبه الذكاء الاصطناعي في ميدورا من هذا التقرير. يُرجى مقارنته بالصفحة.',
  panelTitle: (d) => `لوحة الأيض · ${d}`,
  source: (lab, p) => `المصدر: ${lab} · صفحة ${p}`,
  openReport: 'فتح التقرير',
  trendTitle: (n) => `${n} خلال 6 أشهر`,
  lower: (d, when, v) => `أقل بمقدار ${d} مما كان ${when} (${v})`,
  higher: (d, when, v) => `أعلى بمقدار ${d} مما كان ${when} (${v})`,
  same: (when) => `مثل ما كان ${when}`,
  inMonth: (m) => `في ${m}`, onDate: (d) => `في ${d}`,
  bandNote: (r) => `المنطقة المظللة: نطاق المختبر ${r}`,
  resultsOn: (d) => `النتائج · ${d}`, resultsN: (n) => `${n} نتائج`,
  labRange: 'نطاق المختبر',
  above: 'أعلى من نطاق المختبر', within: 'ضمن نطاق المختبر', below: 'أقل من نطاق المختبر',
  critical: 'يُرجى التواصل مع طبيبك اليوم',
  printedFlag: (f) => `كتب المختبر: ${f}`,
  chartLabel: (n, pts) => `نتائج ${n}: ${pts}`,

  changeSince: 'التغير منذ المرة السابقة',
  noEarlier: (self, n) => self ? 'لا توجد نتيجة سابقة في سجلك.' : `لا توجد نتيجة سابقة في سجل ${n}.`,
  measures: 'ماذا يقيس هذا التحليل', measuresSource: (s) => `عن هذا التحليل: ${s}، المكتبة الوطنية الأمريكية للطب`,
  whereFrom: 'من أين جاءت هذه النتيجة', printedLine: 'السطر المطبوع',
  addQ: 'إضافة إلى أسئلتي', inQ: 'ضمن أسئلتك',
  addedQ: (dr, d) => `أُضيف إلى أسئلتك لزيارة ${dr}، ${d}`,
  removedQ: 'أُزيل من أسئلتك', undo: 'تراجع',

  medsCount: (self, total, rx, mine, n) => `${total} أدوية: ${rx} بوصفة طبية، و${mine} ${self ? 'أضفته بنفسك' : `من إضافة ${n}`}`,
  printedOnRx: (p) => `مكتوب في الوصفة: ${p}`,
  addedBy: (self, n) => self ? 'أضفته بنفسك' : `من إضافة ${n}`,
  rxBy: (dr, d) => `${dr} · ${d}`,
  supply: (end, days, start) => `الوصفة تكفي حتى ${end} (${days} يومًا من ${start})`,

  searchRecords: 'البحث في سجلاتك', recordsN: (n) => `${n} سجلًا`,
  fAll: 'الكل', fLab: 'التحاليل', fRx: 'الوصفات', fVisit: 'الزيارات', fImaging: 'الأشعة', fEcg: 'تخطيط القلب', fOther: 'أخرى',
  noMatch: (q) => `لا يوجد في السجل ما يطابق «${q}».`, clearSearch: 'مسح البحث',
  kind: { lab: 'نتيجة تحليل', prescription: 'وصفة طبية', visit: 'ملخص زيارة', discharge: 'ملخص الخروج من المستشفى', imaging: 'أشعة', ecg: 'تخطيط القلب (ECG)', other: 'أخرى' },

  addTitle: 'إضافة إلى السجل', forP: (n) => `لـ: ${n}`, change: 'تغيير',
  srcScan: 'تصوير أوراق', srcScanSub: 'عدة صفحات في مستند واحد',
  srcPhoto: 'صورة من هاتفك', srcPhotoSub: 'صورة التقطتها من قبل',
  srcFile: 'ملف PDF أو غيره', srcFileSub: 'من الملفات أو Drive أو البريد الإلكتروني',
  srcLink: 'لصق رابط', srcLinkSub: 'رابط نتائج من مختبر أو عيادة',
  srcHospital: 'ربط مستشفى', srcHospitalSub: 'بوابات Epic وOracle Health وathenahealth',

  later: (n) => `تُبنى هذه الشاشة في المرحلة ${n} من الخطة. لا يوجد شيء هنا بعد.`,
  laterTitle: {
    recording: 'تسجيل زيارة', visitNote: 'ملاحظة الزيارة', brief: 'المشاركة الطبية والملف الكامل', notifications: 'الإشعارات',
    settings: 'الملف الشخصي والإعدادات', document: 'المستند', addSource: 'إضافة مستند', family: 'إضافة فرد من العائلة',
    visits: 'الزيارات', ask: 'اسأل',
  },
}

export function useT() {
  const { s } = useSettings()
  return useMemo(() => {
    const lang = s.lang
    const nu = s.numerals === 'arabic' ? 'arab' : 'latn'
    const loc = lang === 'ar' ? `ar-u-ca-gregory-nu-${nu}` : 'en-GB'
    const dOf = (iso: string) => new Date(iso + 'T12:00:00Z')
    const df = (o: Intl.DateTimeFormatOptions) => new Intl.DateTimeFormat(loc, { timeZone: 'UTC', ...o })
    const fmt = {
      num: (n: number, digits?: number) => new Intl.NumberFormat(loc, digits === undefined ? { maximumFractionDigits: 2 } : { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(n),
      int: (n: number) => new Intl.NumberFormat(loc).format(n),
      date: (iso: string) => df({ day: 'numeric', month: 'long', year: 'numeric' }).format(dOf(iso)),
      dayMonth: (iso: string) => df({ day: 'numeric', month: 'long' }).format(dOf(iso)),
      weekday: (iso: string) => df({ weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(dOf(iso)),
      month: (iso: string) => df({ month: 'short' }).format(dOf(iso)),
      monthLong: (iso: string) => df({ month: 'long' }).format(dOf(iso)),
    }
    const l = (x: L) => x[lang]
    /** Text written in place: tr('English', 'عربي'). Every Arabic string is listed in ARABIC_REVIEW.md. */
    const tr = (e: string, a: string) => (lang === 'ar' ? a : e)
    /** A value that may be bilingual or typed by the person in one language. */
    const lx = (x: L | string | undefined) => (x === undefined ? '' : typeof x === 'string' ? x : x[lang])
    return { t: lang === 'ar' ? ar : en, lang, fmt, l, tr, lx, rtl: lang === 'ar' }
  }, [s.lang, s.numerals])
}
