import type { Point, Range } from './data'
import { useT } from './i18n'
import { useRange } from './ui'

/** Domain that holds every value and the lab's range, with a little room. */
function domain(values: number[], r: Range) {
  const edges = [...values, r.lo, r.hi, r.lt, r.ge].filter((x): x is number => x !== undefined)
  let lo = Math.min(...edges), hi = Math.max(...edges)
  const pad = (hi - lo || Math.abs(hi) || 1) * 0.25
  lo -= pad; hi += pad
  return { lo, hi }
}
function band(r: Range, d: { lo: number; hi: number }) {
  if (r.lo !== undefined && r.hi !== undefined) return [r.lo, r.hi]
  if (r.lt !== undefined) return [d.lo, r.lt]
  if (r.ge !== undefined) return [r.ge, d.hi]
  return null
}

/**
 * Values over time. Time runs left to right in both languages (as on the lab reports).
 * Every point carries its value; the shaded band is the lab's own range; the unit is named.
 */
export function TrendChart({ points, range, unit, name, dp = 0 }: { points: Point[]; range: Range; unit: string; name: string; dp?: number }) {
  const { fmt, t } = useT()
  const rt = useRange()
  const d = domain(points.map((p) => p.value), range)
  const b = band(range, d)
  const padX = 9
  const x = (i: number) => (points.length === 1 ? 50 : padX + (i * (100 - 2 * padX)) / (points.length - 1))
  const y = (v: number) => 16 + (1 - (v - d.lo) / (d.hi - d.lo)) * 64 // 16%..80% of the plot height
  const label = t.chartLabel(name, points.map((p) => `${fmt.monthLong(p.date)} ${fmt.num(p.value, dp)} ${unit}`).join(', '))
  return (
    <figure className="m-0">
      <div className="mb-1 text-meta text-ink-2" aria-hidden><bdi dir="ltr">{unit}</bdi></div>
      <svg role="img" aria-label={label} direction="ltr" width="100%" className="block h-[11rem] overflow-visible">
        {b && <rect x="0" width="100%" y={`${y(Math.min(b[1], d.hi))}%`} height={`${y(Math.max(b[0], d.lo)) - y(Math.min(b[1], d.hi))}%`} fill="var(--color-chart)" opacity="0.16" rx="6" />}
        {points.slice(1).map((p, i) => (
          <line key={p.date} x1={`${x(i)}%`} y1={`${y(points[i].value)}%`} x2={`${x(i + 1)}%`} y2={`${y(p.value)}%`} stroke="var(--color-chart)" strokeWidth="2.5" strokeLinecap="round" />
        ))}
        {points.map((p, i) => {
          const last = i === points.length - 1
          return (
            <g key={p.date}>
              <circle cx={`${x(i)}%`} cy={`${y(p.value)}%`} r="6" fill={last ? 'var(--color-chart)' : 'var(--color-card)'} stroke="var(--color-chart)" strokeWidth="2.5" />
              <text x={`${x(i)}%`} y={`${y(p.value) - 7}%`} textAnchor="middle" className="num fill-ink" style={{ fontSize: '0.9375rem', fontWeight: last ? 700 : 500, fontFamily: 'var(--font-sans)' }}>{fmt.num(p.value, dp)}</text>
              <text x={`${x(i)}%`} y="97%" textAnchor="middle" className="fill-ink-2" style={{ fontSize: '0.9375rem', fontWeight: last ? 700 : 400 }}>{fmt.month(p.date)}</text>
            </g>
          )
        })}
      </svg>
      <figcaption className="mt-2 flex items-center gap-2 text-meta text-ink-2">
        <span aria-hidden className="inline-block h-3.5 w-6 shrink-0 rounded bg-chart/20" />
        <span>{t.bandNote('')}<bdi dir="ltr" className="num">{rt(range, unit)}</bdi></span>
      </figcaption>
    </figure>
  )
}

/** One value against the lab's range, as a line with the range shaded and a marker at the value. */
export function RangeBar({ value, range, unit, dp = 0 }: { value: number; range: Range; unit: string; dp?: number }) {
  const { fmt } = useT()
  const d = domain([value], range)
  const b = band(range, d)!
  const pos = (v: number) => Math.max(0, Math.min(100, ((v - d.lo) / (d.hi - d.lo)) * 100))
  const edges = [range.lo, range.hi, range.lt, range.ge].filter((v): v is number => v !== undefined)
  return (
    <div dir="ltr" aria-hidden className="pb-1 pt-9">
      <div className="relative h-3 rounded-full bg-line">
        <div className="absolute inset-y-0 rounded-full bg-chart/35" style={{ left: `${pos(b[0])}%`, width: `${pos(b[1]) - pos(b[0])}%` }} />
        <div className="absolute -top-2 h-7 w-1 -translate-x-1/2 rounded bg-ink" style={{ left: `${pos(value)}%` }} />
        <div className="num absolute -top-9 -translate-x-1/2 whitespace-nowrap text-meta font-bold" style={{ left: `${Math.max(8, Math.min(92, pos(value)))}%` }}>{fmt.num(value, dp)} {unit}</div>
      </div>
      <div className="relative mt-1.5 h-6">
        {edges.map((e) => <span key={e} className="num absolute -translate-x-1/2 text-meta text-ink-2" style={{ left: `${pos(e)}%` }}>{fmt.num(e)}</span>)}
      </div>
    </div>
  )
}
