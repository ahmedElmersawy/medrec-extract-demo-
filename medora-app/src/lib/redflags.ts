// Fixed red-flag rules (code, not AI): if a question describes an emergency sign, Medora shows the
// emergency number before anything else. The list is short on purpose, to avoid false alarms.
type L10n = { en: string; ar: string }

type Rule = { id: string; re: RegExp; what: L10n; mental?: boolean }

const RULES: Rule[] = [
  { id: 'chest', re: /chest (pain|pressure|tight)|pain in (my )?chest|ألم (في )?(ال)?صدر|ضيق (في )?(ال)?صدر|وجع (في )?(ال)?صدر/i, what: { en: 'chest pain or pressure', ar: 'ألم أو ضغط في الصدر' } },
  { id: 'breath', re: /(can'?t|cannot|hard to|trouble|difficulty|struggling to) breath|short(ness)? of breath|صعوب(ة|ه) (في )?(ال)?تنفس|ما (أقدر|اقدر) (أتنفس|اتنفس)|لا أستطيع التنفس|ضيق (في )?(ال)?(تنفس|نفس)/i, what: { en: 'trouble breathing', ar: 'صعوبة في التنفس' } },
  { id: 'stroke', re: /face (is )?droop|slurred speech|(sudden|suddenly).{0,20}(numb|weak)|weak(ness)? (on|in) one side|تنميل مفاجئ|ضعف مفاجئ|ثقل (في )?(ال)?(كلام|لسان)|ميلان (في )?(ال)?(وجه|فم)/i, what: { en: 'signs of a stroke', ar: 'علامات جلطة دماغية' } },
  { id: 'faint', re: /faint(ed|ing)?\b|passed out|unconscious|not waking|إغماء|اغماء|أغمي|فقد(ان)? (ال)?وعي/i, what: { en: 'fainting', ar: 'الإغماء' } },
  { id: 'bleed', re: /(heavy|severe|won'?t stop|nonstop) bleed|bleeding (heavily|a lot|won'?t stop)|(vomit|throw)(ing)? (up )?blood|blood in (my )?vomit|نزيف (شديد|حاد|ما يوقف|لا يتوقف)|(تقيؤ|استفراغ|ترجيع) (ال)?دم/i, what: { en: 'heavy bleeding', ar: 'نزيف شديد' } },
  { id: 'seizure', re: /seizure|convuls|fitting|تشنج|نوب(ة|ه) صرع/i, what: { en: 'a seizure', ar: 'نوبة تشنج' } },
  { id: 'allergy', re: /(throat|tongue|lips?) (is |are )?(swell|swollen|closing)|anaphyla|تورم (في )?(ال)?(حلق|لسان|شفاه|شفايف)/i, what: { en: 'a severe allergic reaction', ar: 'حساسية شديدة' } },
  { id: 'self', re: /suicid|kill (myself|me)|end (my|his|her) life|self[- ]?harm|hurt (myself|me)|انتحار|أقتل نفسي|اقتل نفسي|أنهي حياتي|انهي حياتي|أؤذي نفسي|اذي نفسي/i, what: { en: 'thoughts of self-harm', ar: 'أفكار إيذاء النفس' }, mental: true },
]

export type RedFlag = { id: string; what: L10n; mental: boolean }

export function redFlag(text: string): RedFlag | null {
  const r = RULES.find((x) => x.re.test(text))
  return r ? { id: r.id, what: r.what, mental: Boolean(r.mental) } : null
}

export const EMERGENCY = {
  sa: { number: '997', label: { en: 'Saudi Red Crescent', ar: 'الهلال الأحمر السعودي' }, mental: { number: '937', label: { en: 'MOH 937 line', ar: 'خط وزارة الصحة 937' } } },
  us: { number: '911', label: { en: 'Emergency services', ar: 'خدمات الطوارئ' }, mental: { number: '988', label: { en: '988 Suicide & Crisis Lifeline', ar: 'خط 988 للأزمات' } } },
} as const
