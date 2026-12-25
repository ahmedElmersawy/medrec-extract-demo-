// Plain-language names and one-line descriptions of common tests, in English and Arabic.
// They say what a test measures, never what a result means for the person (that is the doctor's job).
type L10n = { en: string; ar: string }

type Entry = { match: RegExp; name: L10n; about: L10n }

const E: Entry[] = [
  { match: /^(haemoglobin|hemoglobin|hgb|hb)$/i, name: { en: 'Haemoglobin', ar: 'الهيموغلوبين' }, about: { en: 'Carries oxygen in your blood.', ar: 'يحمل الأكسجين في الدم.' } },
  { match: /a1c|hba1c|glycated/i, name: { en: 'HbA1c (3-month sugar)', ar: 'السكر التراكمي' }, about: { en: 'Your average blood sugar over about 3 months.', ar: 'متوسط سكر الدم خلال نحو 3 أشهر.' } },
  { match: /glucose/i, name: { en: 'Blood sugar', ar: 'سكر الدم' }, about: { en: 'The sugar in your blood at the time of the test.', ar: 'كمية السكر في الدم وقت التحليل.' } },
  { match: /^hbf|fetal h/i, name: { en: 'HbF (fetal haemoglobin)', ar: 'الهيموغلوبين الجنيني' }, about: { en: 'A type of haemoglobin; often followed in sickle cell disease.', ar: 'نوع من الهيموغلوبين يُتابع غالبًا في فقر الدم المنجلي.' } },
  { match: /reticulocyte/i, name: { en: 'Young red cells', ar: 'الخلايا الشبكية' }, about: { en: 'How fast your body makes new red blood cells.', ar: 'مدى سرعة الجسم في صنع خلايا دم حمراء جديدة.' } },
  { match: /ferritin/i, name: { en: 'Ferritin (iron store)', ar: 'مخزون الحديد (الفيريتين)' }, about: { en: 'How much iron your body has stored.', ar: 'كمية الحديد المخزنة في الجسم.' } },
  { match: /^ldh|lactate dehydrogenase/i, name: { en: 'LDH', ar: 'إنزيم LDH' }, about: { en: 'An enzyme released when cells are damaged.', ar: 'إنزيم يخرج عند تلف الخلايا.' } },
  { match: /bilirubin/i, name: { en: 'Bilirubin', ar: 'البيليروبين' }, about: { en: 'A yellow substance from old red cells, cleared by the liver.', ar: 'مادة صفراء من خلايا الدم القديمة يتخلص منها الكبد.' } },
  { match: /^ldl/i, name: { en: 'LDL cholesterol', ar: 'كوليسترول LDL' }, about: { en: 'Cholesterol that can build up in blood vessels.', ar: 'كوليسترول قد يتراكم في الأوعية الدموية.' } },
  { match: /^hdl/i, name: { en: 'HDL cholesterol', ar: 'كوليسترول HDL' }, about: { en: 'Cholesterol that helps clear fat from the blood.', ar: 'كوليسترول يساعد على إزالة الدهون من الدم.' } },
  { match: /triglyceride/i, name: { en: 'Triglycerides', ar: 'الدهون الثلاثية' }, about: { en: 'A type of fat in the blood.', ar: 'نوع من الدهون في الدم.' } },
  { match: /^creatinine$/i, name: { en: 'Creatinine (kidneys)', ar: 'الكرياتينين (الكلى)' }, about: { en: 'A waste product the kidneys remove.', ar: 'فضلات تتخلص منها الكلى.' } },
  { match: /egfr/i, name: { en: 'eGFR (kidney filtering)', ar: 'معدل ترشيح الكلى' }, about: { en: 'An estimate of how well your kidneys filter blood.', ar: 'تقدير لمدى كفاءة الكلى في تنقية الدم.' } },
  { match: /albumin.*creatinine|acr|microalb/i, name: { en: 'Urine protein (ACR)', ar: 'البروتين في البول' }, about: { en: 'Protein in the urine, a check on the kidneys.', ar: 'البروتين في البول، فحص للكلى.' } },
  { match: /potassium/i, name: { en: 'Potassium', ar: 'البوتاسيوم' }, about: { en: 'A salt that helps your heart and muscles work.', ar: 'ملح يساعد القلب والعضلات على العمل.' } },
  { match: /sodium/i, name: { en: 'Sodium', ar: 'الصوديوم' }, about: { en: 'A salt that balances water in your body.', ar: 'ملح يوازن الماء في الجسم.' } },
  { match: /^inr|prothrombin/i, name: { en: 'INR (blood thinning)', ar: 'سيولة الدم (INR)' }, about: { en: 'How long your blood takes to clot; checked with warfarin.', ar: 'مدة تجلط الدم؛ يُفحص مع الوارفارين.' } },
  { match: /bnp/i, name: { en: 'NT-proBNP (heart strain)', ar: 'هرمون إجهاد القلب' }, about: { en: 'A hormone released when the heart works harder.', ar: 'هرمون يُفرز عندما يعمل القلب بجهد أكبر.' } },
  { match: /^wbc|white blood/i, name: { en: 'White blood cells', ar: 'كريات الدم البيضاء' }, about: { en: 'Cells that fight infection.', ar: 'خلايا تقاوم العدوى.' } },
  { match: /^rbc|red blood cell count/i, name: { en: 'Red blood cells', ar: 'كريات الدم الحمراء' }, about: { en: 'Cells that carry oxygen.', ar: 'خلايا تحمل الأكسجين.' } },
  { match: /platelet/i, name: { en: 'Platelets', ar: 'الصفائح الدموية' }, about: { en: 'Cells that help blood clot.', ar: 'خلايا تساعد على تجلط الدم.' } },
  { match: /hematocrit|haematocrit|^hct$/i, name: { en: 'Haematocrit', ar: 'الهيماتوكريت' }, about: { en: 'The share of your blood made of red cells.', ar: 'نسبة خلايا الدم الحمراء في الدم.' } },
  { match: /^mcv$/i, name: { en: 'Red cell size (MCV)', ar: 'حجم الكرية الحمراء' }, about: { en: 'The average size of your red blood cells.', ar: 'متوسط حجم خلايا الدم الحمراء.' } },
  { match: /^mchc?$/i, name: { en: 'Haemoglobin per red cell', ar: 'الهيموغلوبين في الكرية' }, about: { en: 'How much haemoglobin each red cell carries.', ar: 'كمية الهيموغلوبين في كل خلية حمراء.' } },
  { match: /rdw/i, name: { en: 'Red cell size range (RDW)', ar: 'تفاوت حجم الكريات' }, about: { en: 'How much your red cells vary in size.', ar: 'مدى اختلاف أحجام خلايا الدم الحمراء.' } },
  { match: /neutrophil/i, name: { en: 'Neutrophils', ar: 'العدلات' }, about: { en: 'White cells that fight bacteria.', ar: 'خلايا بيضاء تقاوم البكتيريا.' } },
  { match: /lymphocyte/i, name: { en: 'Lymphocytes', ar: 'الخلايا اللمفاوية' }, about: { en: 'White cells that fight viruses.', ar: 'خلايا بيضاء تقاوم الفيروسات.' } },
  { match: /^tsh/i, name: { en: 'TSH (thyroid)', ar: 'هرمون الغدة الدرقية' }, about: { en: 'A hormone that controls the thyroid gland.', ar: 'هرمون يتحكم في الغدة الدرقية.' } },
  { match: /vitamin d|25-oh/i, name: { en: 'Vitamin D', ar: 'فيتامين د' }, about: { en: 'A vitamin for bones and muscles.', ar: 'فيتامين للعظام والعضلات.' } },
  { match: /^alt|alanine/i, name: { en: 'ALT (liver)', ar: 'إنزيم الكبد ALT' }, about: { en: 'A liver enzyme.', ar: 'إنزيم من الكبد.' } },
  { match: /^ast|aspartate/i, name: { en: 'AST (liver)', ar: 'إنزيم الكبد AST' }, about: { en: 'An enzyme found in the liver and muscles.', ar: 'إنزيم في الكبد والعضلات.' } },
  { match: /^total cholesterol|^cholesterol/i, name: { en: 'Total cholesterol', ar: 'الكوليسترول الكلي' }, about: { en: 'All the cholesterol in your blood.', ar: 'كل الكوليسترول في الدم.' } },
]

export function testInfo(printed: string): { name: L10n; about: L10n | null } {
  const t = printed.trim()
  const e = E.find((x) => x.match.test(t))
  return e ? { name: e.name, about: e.about } : { name: { en: t, ar: t }, about: null }
}

export type RangeStatus = 'above' | 'below' | 'within' | null

export const numOf = (value: string | null | undefined) => Number((/^\s*[<>≤≥]?\s*(-?\d+(?:\.\d+)?)\s*$/.exec(value ?? '') ?? [])[1])

/** The lab's printed range as numbers: "12.0 - 15.5", "< 2", "> 60". */
export function parseRange(range: string | null | undefined): { lo: number | null; hi: number | null } | null {
  const r = (range ?? '').trim()
  let m: RegExpExecArray | null
  if ((m = /^(-?[\d.]+)\s*[-–]\s*(-?[\d.]+)$/.exec(r))) return { lo: Number(m[1]), hi: Number(m[2]) }
  if ((m = /^[<≤]\s*([\d.]+)$/.exec(r))) return { lo: null, hi: Number(m[1]) }
  if ((m = /^[>≥]\s*([\d.]+)$/.exec(r))) return { lo: Number(m[1]), hi: null }
  return null
}

/** Compares the printed value with the lab's own printed range (code, not AI). Unknown when either can't be read.
 *  A flag the lab printed always wins: Medora never shows a printed H or L as "within". */
export function rangeStatus(value: string | null | undefined, range: string | null | undefined, flag?: string | null): RangeStatus {
  const f = (flag ?? '').trim().toUpperCase()
  const printed: RangeStatus = /^(H|HIGH|HH|\+|A)/.test(f) ? 'above' : /^(L|LOW|LL|-)/.test(f) ? 'below' : null
  const v = numOf(value)
  const r = parseRange(range)
  if (!Number.isNaN(v) && r) {
    const computed: RangeStatus = r.hi != null && v > r.hi ? 'above' : r.lo != null && v < r.lo ? 'below' : 'within'
    return computed === 'within' && printed ? printed : computed
  }
  return printed
}

/** Printed critical / panic flags (HH, LL, "critical", "panic", "*"). */
export const isCritical = (flag?: string | null) => /^(HH|LL)$|crit|panic|\*|!/i.test((flag ?? '').trim())

export const STATUS_TEXT: Record<Exclude<RangeStatus, null>, L10n> = {
  above: { en: "Above the lab's range", ar: 'أعلى من معدل المختبر' },
  below: { en: "Below the lab's range", ar: 'أقل من معدل المختبر' },
  within: { en: "Within the lab's range", ar: 'ضمن معدل المختبر' },
}

// Words that are not lab tests but often appear in answers: what they are, in plain words.
const MORE: { match: RegExp; name: L10n; about: L10n }[] = [
  { match: /sickle cell/i, name: { en: 'Sickle cell disease', ar: 'فقر الدم المنجلي' }, about: { en: 'An inherited blood condition where red cells can change shape and block blood flow.', ar: 'مرض وراثي في الدم تتغير فيه أشكال الخلايا الحمراء وقد تسد مجرى الدم.' } },
  { match: /avascular necrosis/i, name: { en: 'Avascular necrosis', ar: 'نخر العظم اللاوعائي' }, about: { en: 'Bone damage caused by poor blood supply to the bone.', ar: 'تلف في العظم بسبب ضعف وصول الدم إليه.' } },
  { match: /cholecystectomy/i, name: { en: 'Cholecystectomy', ar: 'استئصال المرارة' }, about: { en: 'An operation to remove the gallbladder.', ar: 'عملية لإزالة المرارة.' } },
  { match: /hypertension/i, name: { en: 'Hypertension', ar: 'ارتفاع ضغط الدم' }, about: { en: 'High blood pressure.', ar: 'ضغط دم مرتفع.' } },
  { match: /diabetes/i, name: { en: 'Diabetes', ar: 'السكري' }, about: { en: 'A condition where blood sugar stays too high.', ar: 'حالة يبقى فيها سكر الدم مرتفعًا.' } },
  { match: /\bGERD\b|reflux/i, name: { en: 'GERD (acid reflux)', ar: 'ارتجاع المريء' }, about: { en: 'Stomach acid coming back up into the food pipe.', ar: 'رجوع حمض المعدة إلى المريء.' } },
  { match: /hydroxyurea/i, name: { en: 'Hydroxyurea', ar: 'هيدروكسي يوريا' }, about: { en: 'A medicine often used in sickle cell disease to reduce pain crises.', ar: 'دواء يُستخدم غالبًا في فقر الدم المنجلي لتقليل نوبات الألم.' } },
  { match: /folic acid/i, name: { en: 'Folic acid', ar: 'حمض الفوليك' }, about: { en: 'A B vitamin the body needs to make new cells.', ar: 'فيتامين ب يحتاجه الجسم لصنع خلايا جديدة.' } },
]

// What to look for inside a sentence (English names and the Arabic names above).
const SCAN = [
  'haemoglobin', 'hemoglobin', 'HbA1c', 'glucose', 'HbF', 'reticulocyte count', 'reticulocytes?', 'ferritin', 'LDH', 'bilirubin', 'LDL', 'HDL', 'triglycerides',
  'creatinine', 'eGFR', 'potassium', 'sodium', 'INR', 'NT-proBNP', 'white blood cells', 'WBC', 'platelets', 'haematocrit', 'hematocrit', 'MCV', 'RDW',
  'neutrophils', 'lymphocytes', 'TSH', 'vitamin D', 'ALT', 'AST', 'cholesterol', 'sickle cell disease', 'avascular necrosis', 'cholecystectomy',
  'hypertension', 'diabetes', 'GERD', 'hydroxyurea', 'folic acid',
]
const AR_NAMES = [...E, ...MORE].map((e) => e.name.ar).filter((x) => !/[A-Za-z]/.test(x)).sort((a, b) => b.length - a.length)
const esc = (x: string) => x.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
export const TERM_RE = new RegExp(`(\\b(?:${SCAN.join('|')})\\b|${AR_NAMES.map(esc).join('|')})`, 'gi')

/** A plain explanation for a word found in an answer, or null. */
export function defineTerm(word: string): { name: L10n; about: L10n } | null {
  const w = word.trim()
  const hit = [...E, ...MORE].find((e) => e.match.test(w) || e.name.ar === w || e.name.en.toLowerCase() === w.toLowerCase())
  if (hit) return { name: hit.name, about: hit.about }
  const t = testInfo(w.replace(/s$/, ''))
  return t.about ? { name: t.name, about: t.about } : null
}
