// The one set of sample data (build brief, "One set of sample data"). Every screen, in both languages, reads from here.
// All people, places and values are made up.

export type L = { en: string; ar: string }
export type PersonId = 'nadia' | 'sarah' | 'ahmed'
export type Person = { id: PersonId; name: L; short: L; relation: 'self' | 'daughter' | 'father'; born?: string; email?: string }

export const TODAY = '2026-12-21'

export const people: Person[] = [
  { id: 'nadia', name: { en: 'Nadia Al-Mansoor', ar: 'نادية المنصور' }, short: { en: 'Nadia', ar: 'نادية' }, relation: 'self', born: '1988-04-12', email: 'nadia.mansoor@mail.org' },
  { id: 'sarah', name: { en: 'Sarah Al-Mansoor', ar: 'سارة المنصور' }, short: { en: 'Sarah', ar: 'سارة' }, relation: 'daughter' },
  { id: 'ahmed', name: { en: 'Ahmed Al-Mansoor', ar: 'أحمد المنصور' }, short: { en: 'Ahmed', ar: 'أحمد' }, relation: 'father' },
]

export const doctors = {
  rami: { en: 'Dr. Rami Haddad', ar: 'د. رامي حداد' },
  layla: { en: 'Dr. Layla Khoury', ar: 'د. ليلى خوري' },
}

export const LAB: L = { en: 'City Diagnostics', ar: 'مختبر سيتي للتشخيص' }

export type DocKind = 'lab' | 'prescription' | 'visit' | 'discharge' | 'imaging' | 'ecg' | 'other'
export type Doc = { id: string; kind: DocKind; title: L; source: L; date: string; pages: number }

// 14 records. The visit note of 18 December is not here: it waits for Nadia's check (see `visits`).
export const docs: Doc[] = [
  { id: 'd01', kind: 'lab', title: { en: 'Metabolic panel', ar: 'لوحة الأيض' }, source: LAB, date: '2026-12-14', pages: 2 },
  { id: 'd02', kind: 'prescription', title: { en: 'Prescription: Metformin and Atorvastatin', ar: 'وصفة: Metformin و Atorvastatin' }, source: doctors.rami, date: '2026-11-28', pages: 1 },
  { id: 'd03', kind: 'visit', title: { en: 'Endocrinology visit summary', ar: 'ملخص زيارة الغدد الصماء' }, source: doctors.rami, date: '2026-11-28', pages: 2 },
  { id: 'd04', kind: 'lab', title: { en: 'HbA1c result', ar: 'نتيجة HbA1c' }, source: LAB, date: '2026-10-15', pages: 1 },
  { id: 'd05', kind: 'visit', title: { en: 'Annual check-up summary', ar: 'ملخص الفحص السنوي' }, source: doctors.layla, date: '2026-10-09', pages: 3 },
  { id: 'd06', kind: 'prescription', title: { en: 'Prescription: Lisinopril', ar: 'وصفة: Lisinopril' }, source: doctors.layla, date: '2026-10-09', pages: 1 },
  { id: 'd07', kind: 'lab', title: { en: 'HbA1c result', ar: 'نتيجة HbA1c' }, source: LAB, date: '2026-08-18', pages: 1 },
  { id: 'd08', kind: 'lab', title: { en: 'Lipid panel', ar: 'تحليل الدهون' }, source: LAB, date: '2026-08-18', pages: 1 },
  { id: 'd09', kind: 'lab', title: { en: 'HbA1c result', ar: 'نتيجة HbA1c' }, source: LAB, date: '2026-06-10', pages: 1 },
  { id: 'd10', kind: 'other', title: { en: 'Eye exam report', ar: 'تقرير فحص العين' }, source: { en: 'Vision Plus Eye Clinic', ar: 'عيادة فيجن بلس للعيون' }, date: '2026-05-20', pages: 1 },
  { id: 'd11', kind: 'imaging', title: { en: 'Chest X-ray report', ar: 'تقرير أشعة الصدر' }, source: { en: 'City Imaging', ar: 'سيتي للأشعة' }, date: '2026-03-02', pages: 1 },
  { id: 'd12', kind: 'other', title: { en: 'Vaccination record', ar: 'سجل التطعيمات' }, source: doctors.layla, date: '2026-01-15', pages: 1 },
  { id: 'd14', kind: 'ecg', title: { en: 'ECG report', ar: 'تقرير تخطيط القلب' }, source: { en: 'City Heart Clinic', ar: 'عيادة سيتي للقلب' }, date: '2025-09-03', pages: 1 },
  { id: 'd15', kind: 'discharge', title: { en: 'Hospital discharge summary', ar: 'ملخص الخروج من المستشفى' }, source: { en: 'North Riyadh Hospital', ar: 'مستشفى شمال الرياض' }, date: '2025-06-14', pages: 2 },
]

export type Range = { lo?: number; hi?: number; lt?: number; ge?: number }
export type Point = { date: string; value: number; doc: string }
export type Result = {
  id: string; name: L; en: string; value: number; unit: string; range: Range
  flag: string | null          // the flag printed by the lab, exactly as printed; null when the lab printed none
  critical?: boolean           // the lab marked it critical
  doc: string; page: number; line: string // the printed line, for the source
  measures: L
  dp: number                   // decimals as printed by the lab
  history: Point[]             // oldest first, including this result
}

const MEDLINE = 'MedlinePlus'

export const results: Result[] = [
  {
    id: 'glucose', name: { en: 'Fasting glucose', ar: 'سكر الدم الصائم' }, en: 'Fasting glucose', value: 108, unit: 'mg/dL', range: { lo: 70, hi: 99 }, dp: 0,
    flag: null, doc: 'd01', page: 1, line: 'Glucose, fasting   108   mg/dL   70–99',
    measures: { en: 'The amount of sugar in your blood after not eating for at least 8 hours.', ar: 'كمية السكر في الدم بعد الامتناع عن الأكل 8 ساعات على الأقل.' },
    history: [{ date: '2026-12-14', value: 108, doc: 'd01' }],
  },
  {
    id: 'hba1c', name: { en: 'HbA1c', ar: 'الهيموغلوبين السكري' }, en: 'HbA1c', value: 5.9, unit: '%', range: { lt: 6.5 }, dp: 1,
    flag: null, doc: 'd01', page: 1, line: 'Hemoglobin A1c   5.9   %   < 6.5',
    measures: { en: 'Your average blood sugar over the past 2 to 3 months.', ar: 'متوسط السكر في الدم خلال الشهرين أو الثلاثة الماضية.' },
    history: [
      { date: '2026-06-10', value: 6.4, doc: 'd09' },
      { date: '2026-08-18', value: 6.2, doc: 'd07' },
      { date: '2026-10-15', value: 6.0, doc: 'd04' },
      { date: '2026-12-14', value: 5.9, doc: 'd01' },
    ],
  },
  {
    id: 'ldl', name: { en: 'LDL cholesterol', ar: 'الكوليسترول منخفض الكثافة' }, en: 'LDL cholesterol', value: 94, unit: 'mg/dL', range: { lt: 100 }, dp: 0,
    flag: null, doc: 'd01', page: 1, line: 'LDL cholesterol   94   mg/dL   < 100',
    measures: { en: 'The amount of LDL cholesterol in your blood.', ar: 'كمية الكوليسترول منخفض الكثافة (LDL) في الدم.' },
    history: [{ date: '2026-12-14', value: 94, doc: 'd01' }],
  },
  {
    id: 'egfr', name: { en: 'eGFR (kidney filtering)', ar: 'معدل الترشيح الكبيبي' }, en: 'eGFR', value: 98, unit: 'mL/min', range: { ge: 90 }, dp: 0,
    flag: null, doc: 'd01', page: 1, line: 'eGFR   98   mL/min   ≥ 90',
    measures: { en: 'An estimate of how well your kidneys filter your blood.', ar: 'تقدير لمدى جودة ترشيح الكليتين للدم.' },
    history: [{ date: '2026-12-14', value: 98, doc: 'd01' }],
  },
]
export const MEASURES_SOURCE = MEDLINE

export type Med = {
  id: string; name: string; dose: L; printed?: string; doc?: string; by: 'doctor' | 'self'; prescriber?: L; date?: string
  supply?: { days: number; start: string } // only when the prescription prints quantity and start date
}
export const meds: Med[] = [
  { id: 'metformin', name: 'Metformin', dose: { en: '500 mg, twice a day with meals', ar: '500 mg، مرتين يوميًا مع الوجبات' }, printed: '500mg BID', doc: 'd02', by: 'doctor', prescriber: doctors.rami, date: '2026-11-28', supply: { days: 30, start: '2026-11-28' } },
  { id: 'atorvastatin', name: 'Atorvastatin', dose: { en: '20 mg, once a day at night', ar: '20 mg، مرة يوميًا في الليل' }, printed: '20mg QHS', doc: 'd02', by: 'doctor', prescriber: doctors.rami, date: '2026-11-28' },
  { id: 'lisinopril', name: 'Lisinopril', dose: { en: '10 mg, once a day', ar: '10 mg، مرة يوميًا' }, doc: 'd06', by: 'doctor', prescriber: doctors.layla, date: '2026-10-09' },
  { id: 'vitd', name: 'Vitamin D3', dose: { en: '1000 IU, once a day', ar: '1000 IU، مرة يوميًا' }, by: 'self' },
]

export const allergies = [{ id: 'penicillin', name: { en: 'Penicillin', ar: 'البنسلين' }, reaction: { en: 'rash', ar: 'طفح جلدي' }, doc: 'd05' }]
export const conditions = [
  { id: 't2d', name: { en: 'Type 2 diabetes', ar: 'السكري من النوع الثاني' }, doc: 'd05' },
  { id: 'hld', name: { en: 'Hyperlipidemia', ar: 'ارتفاع دهون الدم' }, doc: 'd05' },
]

export const visits = {
  last: { doctor: doctors.rami, date: '2026-12-18', noteNeedsCheck: true },
  next: { doctor: doctors.layla, date: '2027-01-12' },
}

export const unread = 2

/** Only Nadia has records in the sample; Sarah and Ahmed are empty, so nothing is invented for them. */
export const hasRecords = (id: PersonId) => id === 'nadia'
export const docById = (id: string) => docs.find((d) => d.id === id)!

export function addDays(iso: string, n: number) {
  const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10)
}
/** The last day a supply covers: 30 days from 28 November covers until 27 December. */
export const supplyEnds = (s: { days: number; start: string }) => addDays(s.start, s.days - 1)

export type Status = 'above' | 'within' | 'below'
export function status(r: Result): Status {
  const { lo, hi, lt, ge } = r.range, v = r.value
  if (lo !== undefined && v < lo) return 'below'
  if (hi !== undefined && v > hi) return 'above'
  if (lt !== undefined && v >= lt) return 'above'
  if (ge !== undefined && v < ge) return 'below'
  return 'within'
}
