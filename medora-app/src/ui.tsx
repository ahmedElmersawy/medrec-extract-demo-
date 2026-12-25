import { ArrowDown, ArrowUp, Check, ChevronLeft, ChevronRight, Minus, TriangleAlert, type LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import { status, type Range, type Result } from './data'
import { useStore, type Person } from './store'
import { useSettings, useT } from './i18n'

export const cx = (...c: (string | false | null | undefined)[]) => c.filter(Boolean).join(' ')

/** Icons that point along the reading direction flip in Arabic. */
export function Fwd({ size = 22, className = '' }: { size?: number; className?: string }) {
  return <ChevronRight aria-hidden size={size} className={cx('shrink-0 rtl:-scale-x-100', className)} />
}
export function BackIcon({ size = 26 }: { size?: number }) {
  return <ChevronLeft aria-hidden size={size} className="shrink-0 rtl:-scale-x-100" />
}

type BtnProps = { children: ReactNode; onClick?: () => void; icon?: LucideIcon; variant?: 'primary' | 'secondary' | 'onDark' | 'quiet'; className?: string; disabled?: boolean; label?: string }
/** One filled (primary) button per screen. Everything else is secondary, quiet or on the dark card. */
export function Button({ children, onClick, icon: Icon, variant = 'secondary', className, disabled, label }: BtnProps) {
  const v = {
    primary: 'bg-accent text-white active:bg-accent-press',
    secondary: 'bg-card text-ink border border-field active:bg-tint',
    onDark: 'bg-hero-btn text-hero-btn-ink active:bg-hero-btn-press',
    quiet: 'text-ink underline underline-offset-4 decoration-1 px-2',
  }[variant]
  return (
    <button type="button" onClick={onClick} disabled={disabled} aria-label={label}
      className={cx('inline-flex min-h-12 items-center justify-center gap-2.5 rounded-full px-5 py-2.5 text-lead font-semibold text-center transition-colors disabled:opacity-50', v, className)}>
      {Icon && <Icon aria-hidden size={22} className="shrink-0" />}
      <span>{children}</span>
    </button>
  )
}

export function Card({ children, className, as: As = 'div' }: { children: ReactNode; className?: string; as?: 'div' | 'section' | 'ul' }) {
  return <As className={cx('rounded-card border border-line bg-card', className)}>{children}</As>
}

/** A tappable row: icon square (document type only), title, lines under it, and a forward chevron. */
export function Row({ title, sub, meta, icon: Icon, onClick, end, badge, className }: {
  title: ReactNode; sub?: ReactNode; meta?: ReactNode; icon?: LucideIcon; onClick?: () => void; end?: ReactNode; badge?: ReactNode; className?: string
}) {
  const body = (
    <>
      {Icon && <span className="mt-0.5 grid size-11 shrink-0 place-items-center rounded-xl bg-tint text-ink"><Icon aria-hidden size={22} /></span>}
      <span className="min-w-0 flex-1 text-start">
        <span className="block text-lead font-semibold [overflow-wrap:anywhere]">{title}</span>
        {sub && <span className="mt-0.5 block text-body text-ink-2">{sub}</span>}
        {meta && <span className="mt-0.5 block text-meta text-ink-2">{meta}</span>}
        {badge && <span className="mt-2 block">{badge}</span>}
      </span>
      {end}
      {onClick && <Fwd className="mt-1 text-ink-2" />}
    </>
  )
  const cls = cx('flex w-full min-h-12 items-start gap-3.5 px-4 py-3.5', className)
  return onClick ? <button type="button" onClick={onClick} className={cx(cls, 'active:bg-tint')}>{body}</button> : <div className={cls}>{body}</div>
}

/** Rows inside one card, divided by lines. */
export function RowGroup({ children, className }: { children: ReactNode; className?: string }) {
  return <Card className={cx('divide-y divide-line overflow-hidden', className)}>{children}</Card>
}

export function SectionHead({ title, action, onAction, count, id }: { title: string; action?: string; onAction?: () => void; count?: string; id?: string }) {
  return (
    <div className="mb-3 mt-8 flex flex-wrap items-end justify-between gap-x-4 gap-y-1">
      <h2 id={id} className="text-h2 font-semibold">{title}</h2>
      {count && <span className="text-meta text-ink-2">{count}</span>}
      {action && <button type="button" onClick={onAction} className="-my-2 min-h-12 min-w-12 px-1 text-meta font-semibold text-ink underline underline-offset-4">{action}</button>}
    </div>
  )
}

/** Badges only for "act or wait": Uploading, Reading, Try again, Needs your check. */
export function Badge({ children, tone = 'warn' }: { children: ReactNode; tone?: 'warn' | 'err' | 'tint' }) {
  const t = { warn: 'bg-warn-bg text-warn', err: 'bg-err-bg text-err', tint: 'bg-tint text-ink' }[tone]
  return <span className={cx('inline-block rounded-lg px-2.5 py-1 text-meta font-semibold', t)}>{children}</span>
}

// ---------------------------------------------------------------- values
/** A number with its unit, kept left-to-right inside Arabic. */
export function Val({ v, unit, digits, className }: { v: number; unit?: string; digits?: number; className?: string }) {
  const { fmt } = useT()
  return <bdi dir="ltr" className={cx('num whitespace-nowrap', className)}>{fmt.num(v, digits)}{unit ? (unit === '%' ? ' %' : ` ${unit}`) : ''}</bdi>
}
export function useRange() {
  const { fmt } = useT()
  return (r: Range, unit?: string) => {
    const n = (x: number) => fmt.num(x)
    const s = r.lo !== undefined && r.hi !== undefined ? `${n(r.lo)}–${n(r.hi)}` : r.lt !== undefined ? `< ${n(r.lt)}` : r.ge !== undefined ? `≥ ${n(r.ge)}` : ''
    return s + (unit ? (unit === '%' ? ' %' : ` ${unit}`) : '')
  }
}
export function RangeText({ r, unit }: { r: Range; unit?: string }) {
  const rt = useRange()
  return <bdi dir="ltr" className="num">{rt(r, unit)}</bdi>
}

/** Word + arrow + colour, never colour alone. A printed flag is shown as printed; critical says to contact the doctor. */
export function StatusTag({ r }: { r: Result }) {
  const { t } = useT()
  if (r.critical) return <span className="inline-flex items-start gap-1.5 rounded-lg bg-err-bg px-2.5 py-1 text-meta font-semibold text-err"><TriangleAlert aria-hidden size={18} className="mt-[0.1em] shrink-0" /><span>{t.critical}</span></span>
  const s = status(r)
  const Icon = s === 'above' ? ArrowUp : s === 'below' ? ArrowDown : Minus
  const word = { above: t.above, below: t.below, within: t.within }[s]
  return (
    <span className={cx('inline-flex items-start gap-1.5 rounded-lg py-1 text-meta font-semibold', s === 'within' ? 'text-ink-2' : 'bg-warn-bg px-2.5 text-warn')}>
      <Icon aria-hidden size={18} strokeWidth={2.4} className="mt-[0.1em] shrink-0" />
      <span>{word}{r.flag && <span className="font-normal"> · {t.printedFlag(r.flag)}</span>}</span>
    </span>
  )
}

// ---------------------------------------------------------------- people
export function usePerson() {
  const { s } = useSettings()
  const st = useStore()
  const { l } = useT()
  const p = st.people.find((x) => x.id === s.person) ?? st.people[0]
  return { p, self: p.relation === 'self', short: l(p.short), full: l(p.name) }
}
/** No stock or generated faces: the person's own photo if they added one, otherwise initials. */
export function Avatar({ p, size = 48 }: { p: Person; size?: number }) {
  const { l } = useT()
  if (p.photo) return <img src={p.photo} alt="" className="shrink-0 rounded-full object-cover ring-1 ring-line" style={{ width: size, height: size }} />
  return (
    <span aria-hidden className="grid shrink-0 place-items-center rounded-full bg-tint font-semibold text-ink ring-1 ring-line"
      style={{ width: size, height: size, fontSize: `max(${size * 0.4}px, 0.8125rem)` }}>{l(p.short).slice(0, 1)}</span>
  )
}

/** A labelled text field with a 3:1 border. */
export function Field({ label, value, onChange, type = 'text', hint, error, inputMode, autoComplete, dir, multiline, placeholder }: {
  label: string; value: string; onChange: (v: string) => void; type?: string; hint?: string; error?: string; inputMode?: 'numeric' | 'tel' | 'email' | 'text'
  autoComplete?: string; dir?: 'ltr' | 'rtl' | 'auto'; multiline?: boolean; placeholder?: string
}) {
  const id = 'f' + label.replace(/\W+/g, '').slice(0, 20)
  const cls = cx('mt-1.5 block w-full rounded-xl border bg-card px-4 text-body outline-none focus:border-mark focus:ring-2 focus:ring-mark/30', error ? 'border-err' : 'border-field', multiline ? 'min-h-28 py-3' : 'min-h-12')
  return (
    <div className="mt-4">
      <label htmlFor={id} className="block text-body font-semibold">{label}</label>
      {hint && <p className="text-meta text-ink-2">{hint}</p>}
      {multiline
        ? <textarea id={id} value={value} onChange={(e) => onChange(e.target.value)} dir={dir} placeholder={placeholder} className={cls} />
        : <input id={id} value={value} onChange={(e) => onChange(e.target.value)} type={type} inputMode={inputMode} autoComplete={autoComplete} dir={dir} placeholder={placeholder} className={cls} aria-invalid={error ? true : undefined} />}
      {error && <p role="alert" className="mt-1 text-meta font-semibold text-err">{error}</p>}
    </div>
  )
}

/** A notice in the page: info (tint), warning or error. Text is always ink-dark on its tint. */
export function Notice({ tone = 'tint', title, children, icon: Icon }: { tone?: 'tint' | 'warn' | 'err'; title?: string; children?: ReactNode; icon?: LucideIcon }) {
  const t = { tint: 'bg-tint text-ink', warn: 'bg-warn-bg text-warn', err: 'bg-err-bg text-err' }[tone]
  return (
    <div role={tone === 'tint' ? undefined : 'alert'} className={cx('flex gap-3 rounded-card px-4 py-3.5', t)}>
      {Icon && <Icon aria-hidden size={22} className="mt-0.5 shrink-0" />}
      <div className="min-w-0 flex-1">
        {title && <p className="text-body font-semibold">{title}</p>}
        {children && <div className={cx('text-body', title && 'mt-0.5')}>{children}</div>}
      </div>
    </div>
  )
}

/** A yes/no switch with its label, 48 px tall. */
export function Switch({ label, sub, on, onChange }: { label: string; sub?: ReactNode; on: boolean; onChange: (v: boolean) => void }) {
  return (
    <button type="button" role="switch" aria-checked={on} onClick={() => onChange(!on)} className="flex w-full min-h-14 items-start gap-4 px-4 py-3.5 text-start active:bg-tint">
      <span className="min-w-0 flex-1"><span className="block text-lead font-semibold">{label}</span>{sub && <span className="mt-0.5 block text-meta text-ink-2">{sub}</span>}</span>
      <span aria-hidden className={cx('relative mt-0.5 h-8 w-14 shrink-0 rounded-full border-2 transition-colors', on ? 'border-accent bg-accent' : 'border-field bg-card')}>
        <span className={cx('absolute top-0.5 size-6 rounded-full transition-all', on ? 'bg-white [inset-inline-start:26px]' : 'bg-ink-2 [inset-inline-start:2px]')} />
      </span>
    </button>
  )
}

/** A choice among a few options (radio buttons, 48 px each). */
export function Choice<T extends string>({ label, value, options, onChange }: { label: string; value: T; options: [T, string, string?][]; onChange: (v: T) => void }) {
  return (
    <fieldset className="mt-4">
      <legend className="text-body font-semibold">{label}</legend>
      <div className="mt-2 divide-y divide-line overflow-hidden rounded-card border border-line bg-card">
        {options.map(([v, text, sub]) => (
          <button key={v} type="button" role="radio" aria-checked={value === v} onClick={() => onChange(v)} className="flex w-full min-h-12 items-center gap-3 px-4 py-3 text-start active:bg-tint">
            <span aria-hidden className={cx('grid size-6 shrink-0 place-items-center rounded-full border-2', value === v ? 'border-mark' : 'border-field')}>{value === v && <span className="size-3 rounded-full bg-mark" />}</span>
            <span className="min-w-0 flex-1"><span className="block text-body font-medium">{text}</span>{sub && <span className="block text-meta text-ink-2">{sub}</span>}</span>
          </button>
        ))}
      </div>
    </fieldset>
  )
}

/** A tick box (checkbox), 48 px. */
export function Tick({ label, on, onChange, sub }: { label: ReactNode; on: boolean; onChange: (v: boolean) => void; sub?: ReactNode }) {
  return (
    <button type="button" role="checkbox" aria-checked={on} onClick={() => onChange(!on)} className="flex w-full min-h-12 items-start gap-3 py-2.5 text-start">
      <span aria-hidden className={cx('mt-0.5 grid size-6 shrink-0 place-items-center rounded-md border-2', on ? 'border-accent bg-accent text-white' : 'border-field bg-card')}>{on && <Check size={16} strokeWidth={3} />}</span>
      <span className="min-w-0 flex-1"><span className="block text-body font-medium">{label}</span>{sub && <span className="block text-meta text-ink-2">{sub}</span>}</span>
    </button>
  )
}

/** Plain loading line: a spinner and words; no skeleton shimmer. */
export function Loading({ text }: { text: string }) {
  return <p role="status" className="flex items-center gap-3 py-4 text-body text-ink-2"><span aria-hidden className="size-5 animate-spin rounded-full border-2 border-line border-t-mark motion-reduce:animate-none" />{text}</p>
}
