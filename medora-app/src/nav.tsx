import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { previewQuery } from './lib/preview'

export type Tab = 'home' | 'records' | 'visits' | 'ask'
export type Seg = 'timeline' | 'meds' | 'labs'
/** A screen. `name` picks it; `id` and `seg` say which item or part. */
export type Route = { name: string; id?: string; seg?: Seg; from?: string }

type Sheet = null | 'add' | 'person'
type Toast = null | { text: string; undo?: () => void; id: number }
type Nav = {
  tab: Tab; route: Route; depth: number
  go: (r: Route) => void; back: () => void; replace: (r: Route) => void; setTab: (t: Tab, r?: Route) => void
  sheet: Sheet; openSheet: (s: Sheet) => void
  toast: Toast; showToast: (text: string, undo?: () => void) => void
}
const NavCtx = createContext<Nav>(null!)
const root = (t: Tab): Route => (t === 'records' ? { name: 'records', seg: 'labs' } : { name: t })
const TAB_OF: Record<string, Tab> = { records: 'records', lab: 'records', doc: 'records', med: 'records', 'med-edit': 'records', allergies: 'records', appts: 'records', 'appt-edit': 'records', summary: 'records', visits: 'visits', visit: 'visits', consent: 'visits', recording: 'visits', typed: 'visits', ask: 'ask', 'ask-history': 'ask' }

function initial(): { tab: Tab; stack: Route[] } {
  // Preview and test links: ?r=<screen>[:<id>], e.g. r=labs, r=lab:hba1c, r=visit:v1, r=doc:d01
  const raw = previewQuery.get('r') || 'home'
  const [name, id] = raw.replace(/^lab-/, 'lab:').split(':')
  if (name === 'timeline' || name === 'meds' || name === 'labs') return { tab: 'records', stack: [{ name: 'records', seg: name }] }
  const tab = TAB_OF[name] ?? 'home'
  const r: Route = { name, id }
  const base = root(tab)
  return { tab, stack: name === base.name ? [base] : [base, r] }
}

export function NavProvider({ children }: { children: ReactNode }) {
  const [st, setSt] = useState(initial)
  const [sheet, openSheet] = useState<Sheet>(() => (previewQuery.get('sheet') as Sheet) || null)
  const [toast, setToast] = useState<Toast>(null)
  const route = st.stack[st.stack.length - 1]
  useEffect(() => { window.scrollTo(0, 0) }, [route])
  useEffect(() => {
    if (!toast) return
    const id = setTimeout(() => setToast((t) => (t?.id === toast.id ? null : t)), 6000)
    return () => clearTimeout(id)
  }, [toast])
  const nav: Nav = {
    tab: st.tab, route, depth: st.stack.length,
    go: (r) => setSt((o) => ({ ...o, stack: r.name === 'records' && o.stack.length === 1 ? [r] : [...o.stack, r] })),
    back: () => setSt((o) => (o.stack.length > 1 ? { ...o, stack: o.stack.slice(0, -1) } : { ...o, stack: [root(o.tab)] })),
    replace: (r) => setSt((o) => ({ ...o, stack: [...o.stack.slice(0, -1), r] })),
    setTab: (t, r) => setSt({ tab: t, stack: !r ? [root(t)] : r.name === root(t).name ? [r] : [root(t), r] }),
    sheet, openSheet,
    toast, showToast: (text, undo) => setToast(text ? { text, undo, id: Date.now() } : null),
  }
  return <NavCtx.Provider value={nav}>{children}</NavCtx.Provider>
}
export const useNav = () => useContext(NavCtx)

// Questions the person wants to ask at the next visit (kept on this phone). Free text or a result id.
const QKEY = 'medora.v8.questions'
export type Q = { id: string; text: string; from?: string }
const QCtx = createContext<{ list: Q[]; has: (from: string) => boolean; add: (q: Q) => void; remove: (id: string) => void }>(null!)
export function QuestionsProvider({ children }: { children: ReactNode }) {
  const [list, setList] = useState<Q[]>(() => { try { const v = JSON.parse(localStorage.getItem(QKEY) || '[]'); return Array.isArray(v) && typeof v[0] !== 'string' ? v : [] } catch { return [] } })
  useEffect(() => { localStorage.setItem(QKEY, JSON.stringify(list)) }, [list])
  return <QCtx.Provider value={{ list, has: (from) => list.some((q) => q.from === from), add: (q) => setList((o) => [...o.filter((x) => x.id !== q.id), q]), remove: (id) => setList((o) => o.filter((x) => x.id !== id && x.from !== id)) }}>{children}</QCtx.Provider>
}
export const useQuestions = () => useContext(QCtx)
