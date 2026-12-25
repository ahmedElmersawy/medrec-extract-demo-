import { Bell, Building2, Camera, Check, ChevronDown, FileStack, FileText, Folder, House, Image, Link2, MessageCircle, Mic, Plus, ScanLine, X, type LucideIcon } from 'lucide-react'
import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useStore } from './store'
import { useSettings, useT } from './i18n'
import { useNav, type Tab } from './nav'
import { Avatar, BackIcon, cx, Fwd, usePerson } from './ui'

/** Tab roots: whose record is open, the switcher, the bell and the profile. */
/** The top of Home and Records. `share` adds the Medical Share & Packet shortcut (Records). */
export function Header({ share }: { share?: boolean } = {}) {
  const { t, fmt } = useT()
  const { self, full, short } = usePerson()
  const nav = useNav()
  const st = useStore()
  const unread = st.notices.filter((n) => !n.read).length
  const me = st.people.find((p) => p.relation === 'self') ?? st.people[0]
  return (
    <>
      <header className="sticky top-0 z-20 border-b border-line bg-page/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-[480px] items-center gap-3 px-5 pb-3 pt-[max(12px,var(--sat))]">
          <div className="min-w-0 flex-1">
            <div className="text-meta text-ink-2">{self ? t.yourRecord : t.recordOf(short)}</div>
            <button type="button" onClick={() => nav.openSheet('person')} aria-label={t.changePerson(full)} aria-haspopup="dialog"
              className="mt-1 inline-flex min-h-12 max-w-full items-center gap-1.5 rounded-full bg-tint py-2 pe-3 ps-4 text-start active:bg-line">
              <span className="min-w-0 text-lead font-semibold [overflow-wrap:anywhere]">{full}</span>
              <ChevronDown aria-hidden size={20} className="shrink-0" />
            </button>
          </div>
          {share && (
            <button type="button" onClick={() => nav.go({ name: 'brief-new' })} aria-label={t.shareTitle}
              className="grid size-12 shrink-0 place-items-center rounded-full border border-line bg-card active:bg-tint">
              <FileStack aria-hidden size={22} />
            </button>
          )}
          <button type="button" onClick={() => nav.go({ name: 'notifications' })}
            aria-label={unread ? `${t.notifications}, ${t.unreadN(fmt.int(unread))}` : t.notifications}
            className="relative grid size-12 shrink-0 place-items-center rounded-full border border-line bg-card active:bg-tint">
            <Bell aria-hidden size={22} />
            {unread > 0 && <span aria-hidden className="absolute -end-1 -top-1 grid min-w-6 place-items-center rounded-full bg-ink px-1.5 text-tab font-semibold leading-6 text-on-ink">{fmt.int(unread)}</span>}
          </button>
          <button type="button" onClick={() => nav.go({ name: 'settings' })} aria-label={t.profile} className="shrink-0 rounded-full">
            <Avatar p={me} size={48} />
          </button>
        </div>
      </header>
      {!self && <ViewingBar name={short} />}
    </>
  )
}

/** On every screen while someone else's record is open. */
export function ViewingBar({ name }: { name: string }) {
  const { t } = useT()
  const nav = useNav()
  return (
    <div role="status" className="border-b border-line bg-tint">
      <div className="mx-auto flex max-w-[480px] flex-wrap items-center gap-x-2 px-5 py-1">
        <span className="py-2 text-body font-medium">{t.viewing(name)}</span>
        <span aria-hidden>·</span>
        <button type="button" onClick={() => nav.openSheet('person')} className="min-h-12 min-w-12 px-1 text-body font-semibold underline underline-offset-4">{t.switchP}</button>
      </div>
    </div>
  )
}

/** Pushed screens: back to where you came from, and the screen's name. */
export function BackHeader({ label }: { label: string }) {
  const { t } = useT()
  const nav = useNav()
  const { self, short } = usePerson()
  return (
    <>
      <header className="sticky top-0 z-20 border-b border-line bg-page/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-[480px] items-center px-2 pb-1 pt-[max(8px,var(--sat))]">
          <button type="button" onClick={nav.back} className="inline-flex min-h-12 items-center gap-1 rounded-full pe-4 ps-2 text-lead font-semibold active:bg-tint">
            <BackIcon /><span>{label}</span><span className="sr-only">, {t.back}</span>
          </button>
        </div>
      </header>
      {!self && <ViewingBar name={short} />}
    </>
  )
}

/* Filled shapes for the selected tab (the outline icon is used otherwise). */
function FilledTab({ id }: { id: Tab }) {
  const p = { width: 24, height: 24, viewBox: '0 0 24 24', 'aria-hidden': true as const }
  const line = { fill: 'none', stroke: 'currentColor', strokeWidth: 2.2, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const }
  switch (id) {
    case 'home': return <svg {...p}><path fill="currentColor" d="M3.5 10.2 12 3l8.5 7.2V20a1 1 0 0 1-1 1H15v-6.5a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1V21H4.5a1 1 0 0 1-1-1z" /></svg>
    case 'records': return <svg {...p}><path fill="currentColor" d="M2.5 6.5a2 2 0 0 1 2-2h5.2l2 2h7.8a2 2 0 0 1 2 2V18a2 2 0 0 1-2 2h-15a2 2 0 0 1-2-2z" /></svg>
    case 'visits': return <svg {...p}><rect x="8.5" y="2" width="7" height="12.5" rx="3.5" fill="currentColor" /><path {...line} d="M19 10.5v.5a7 7 0 0 1-14 0v-.5M12 18v3.5" /></svg>
    case 'ask': return <svg {...p}><path fill="currentColor" stroke="currentColor" strokeWidth={2} strokeLinejoin="round" d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z" /></svg>
  }
}

const TABS: { id: Tab; icon: LucideIcon; key: 'tabHome' | 'tabRecords' | 'tabVisits' | 'tabAsk' }[] = [
  { id: 'home', icon: House, key: 'tabHome' },
  { id: 'records', icon: Folder, key: 'tabRecords' },
  { id: 'visits', icon: Mic, key: 'tabVisits' },
  { id: 'ask', icon: MessageCircle, key: 'tabAsk' },
]
export function TabBar() {
  const { t } = useT()
  const nav = useNav()
  // The floating Add button shows on the first screen of Home, Records and Visits. On Ask the question box takes that place.
  const showAdd = nav.depth === 1 && nav.tab !== 'ask'
  return (
    <>
    {showAdd && (
      <button type="button" aria-haspopup="dialog" aria-label={t.tabAdd} onClick={() => nav.openSheet('add')}
        className="fixed bottom-[calc(93px+var(--sab))] end-[max(16px,calc((100vw-480px)/2+16px))] z-30 grid size-14 place-items-center rounded-full bg-accent text-white shadow-[0_6px_16px_rgba(18,60,70,0.28)] active:scale-95 motion-reduce:active:scale-100">
        <Plus aria-hidden size={28} strokeWidth={2.4} />
      </button>
    )}
    <nav aria-label="Medora" className="fixed inset-x-0 bottom-0 z-30 border-t border-line bg-card pb-[var(--sab)]">
      <ul className="mx-auto flex max-w-[480px]">
        {TABS.map(({ id, icon: Icon, key }) => {
          const on = id === nav.tab
          return (
            <li key={id} className="flex-1">
              <button type="button" aria-current={on ? 'page' : undefined} onClick={() => nav.setTab(id)}
                className={cx('flex min-h-[76px] w-full flex-col items-center justify-center gap-1.5 px-0.5 pb-2.5 pt-3', on ? 'text-mark' : 'text-ink-2')}>
                <span className={cx('grid h-9 w-16 place-items-center rounded-full', on && 'bg-tint')}>
                  {on ? <FilledTab id={id} /> : <Icon aria-hidden size={24} strokeWidth={2} />}
                </span>
                <span className="text-tab font-medium">{t[key]}</span>
              </button>
            </li>
          )
        })}
      </ul>
    </nav>
    </>
  )
}

export function Sheet({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const { t } = useT()
  const ref = useRef<HTMLDivElement>(null)
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null
    ref.current?.focus()
    const k = (e: KeyboardEvent) => e.key === 'Escape' && onClose()
    addEventListener('keydown', k)
    document.body.style.overflow = 'hidden'
    return () => { removeEventListener('keydown', k); document.body.style.overflow = ''; prev?.focus() }
  }, [onClose])
  return (
    <div className="fixed inset-0 z-40 flex items-end justify-center">
      <div className="fade-in absolute inset-0 bg-scrim/40 dark-scrim" onClick={onClose} aria-hidden />
      <div ref={ref} role="dialog" aria-modal="true" aria-labelledby="sheet-title" tabIndex={-1}
        className="sheet-up relative max-h-[92dvh] w-full max-w-[480px] overflow-y-auto rounded-t-[24px] bg-page px-5 pb-[max(20px,var(--sab))] pt-3 outline-none">
        <div aria-hidden className="mx-auto mb-2 h-1.5 w-10 rounded-full bg-line" />
        <div className="flex items-center gap-3">
          <h2 id="sheet-title" className="flex-1 text-h1 font-semibold">{title}</h2>
          <button type="button" onClick={onClose} aria-label={t.close} className="grid size-12 place-items-center rounded-full border border-line bg-card active:bg-tint"><X aria-hidden size={22} /></button>
        </div>
        <div className="mt-4">{children}</div>
      </div>
    </div>
  )
}

/** Switch person: tap the name (1), tap the person (2). */
export function PersonSheet() {
  const { t, l, tr } = useT()
  const { s, set } = useSettings()
  const nav = useNav()
  const st = useStore()
  const close = () => nav.openSheet(null)
  return (
    <Sheet title={t.whoseRecord} onClose={close}>
      <ul className="divide-y divide-line overflow-hidden rounded-card border border-line bg-card">
        {st.people.map((p) => {
          const on = p.id === s.person
          const rel = relationText(p.relation, tr)
          return (
            <li key={p.id}>
              <button type="button" aria-current={on ? 'true' : undefined}
                onClick={() => { set({ person: p.id }); close(); nav.setTab(nav.tab) }}
                className="flex min-h-16 w-full items-center gap-3.5 px-4 py-3 text-start active:bg-tint">
                <Avatar p={p} size={44} />
                <span className="min-w-0 flex-1">
                  <span className="block text-lead font-semibold [overflow-wrap:anywhere]">{l(p.name)}</span>
                  <span className="block text-meta text-ink-2">{rel}</span>
                </span>
                {on && <Check aria-label={t.open} size={24} className="shrink-0 text-mark" strokeWidth={2.6} />}
              </button>
            </li>
          )
        })}
      </ul>
      <button type="button" onClick={() => { close(); nav.go({ name: 'family-add' }) }}
        className="mt-3 flex min-h-14 w-full items-center gap-3 rounded-card border border-line bg-card px-4 text-lead font-semibold active:bg-tint">
        <Plus aria-hidden size={22} />{t.addFamily}
      </button>
    </Sheet>
  )
}

export function AddSheet() {
  const { t } = useT()
  const nav = useNav()
  const { short } = usePerson()
  const close = () => nav.openSheet(null)
  const items: [LucideIcon, string, string, string][] = [
    [ScanLine, t.srcScan, t.srcScanSub, 'scan'], [Image, t.srcPhoto, t.srcPhotoSub, 'photo'], [FileText, t.srcFile, t.srcFileSub, 'file'],
    [Link2, t.srcLink, t.srcLinkSub, 'link'], [Building2, t.srcHospital, t.srcHospitalSub, 'hospital'],
  ]
  return (
    <Sheet title={t.addTitle} onClose={close}>
      <div className="mb-3 flex flex-wrap items-center gap-x-2 rounded-card bg-tint px-4 py-1">
        <span className="py-2 text-body font-semibold">{t.forP(short)}</span>
        <span aria-hidden>·</span>
        <button type="button" onClick={() => nav.openSheet('person')} className="min-h-12 min-w-12 px-1 text-body font-semibold underline underline-offset-4">{t.change}</button>
      </div>
      <ul className="divide-y divide-line overflow-hidden rounded-card border border-line bg-card">
        {items.map(([Icon, title, sub, src], i) => (
          <li key={title}>
            <button type="button" onClick={() => { close(); nav.go({ name: 'add', id: src }) }} className="flex min-h-16 w-full items-center gap-3.5 px-4 py-3 text-start active:bg-tint">
              <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-tint">{i === 0 ? <Camera aria-hidden size={22} /> : <Icon aria-hidden size={22} />}</span>
              <span className="min-w-0 flex-1"><span className="block text-lead font-semibold">{title}</span><span className="block text-meta text-ink-2">{sub}</span></span>
              <Fwd className="text-ink-2" />
            </button>
          </li>
        ))}
      </ul>
    </Sheet>
  )
}

export function Toast() {
  const { t } = useT()
  const { toast, showToast } = useNav()
  if (!toast || !toast.text) return null
  return (
    <div role="status" aria-live="polite" className="fixed inset-x-0 bottom-[calc(88px+var(--sab))] z-50 px-4">
      <div className="fade-in mx-auto flex max-w-[448px] items-center gap-3 rounded-card bg-ink px-4 py-2 text-on-ink">
        <span className="flex-1 py-1.5 text-body">{toast.text}</span>
        {toast.undo && <button type="button" onClick={() => { toast.undo!(); showToast('') }} className="min-h-12 px-2 text-body font-semibold underline underline-offset-4">{t.undo}</button>}
      </div>
    </div>
  )
}

/** The page body: a single column, room for the tab bar. */
export function Page({ children, className }: { children: ReactNode; className?: string }) {
  return <main className={cx('mx-auto max-w-[480px] px-5 pb-[calc(176px+var(--sab))] pt-5', className)}>{children}</main>
}
export { Fwd }

export function relationText(r: string, tr: (e: string, a: string) => string) {
  return ({ self: tr('You', 'أنت'), daughter: tr('Daughter', 'الابنة'), son: tr('Son', 'الابن'), father: tr('Father', 'الأب'), mother: tr('Mother', 'الأم'), spouse: tr('Husband or wife', 'الزوج أو الزوجة'), other: tr('Family member', 'فرد من العائلة') } as Record<string, string>)[r] ?? r
}

/** Shown on every screen while the phone has no connection. */
export function OfflineBar() {
  const { tr } = useT()
  const st = useStore()
  if (st.online) return null
  return (
    <div role="status" className="sticky top-0 z-30 bg-warn-bg text-warn">
      <p className="mx-auto max-w-[480px] px-5 py-2 text-meta font-semibold">{tr("You're offline. Saved records still open. New uploads and recordings wait and send later.", 'أنت غير متصل. السجلات المحفوظة متاحة. ما تضيفه أو تسجله الآن ينتظر ويُرسل لاحقًا.')}</p>
    </div>
  )
}

/** Test build only: the access code that switches on reading, visit notes and AI answers, typed where it is needed. */
export function CodeBox({ onSaved, className }: { onSaved: () => void; className?: string }) {
  const { tr } = useT()
  const st = useStore()
  const [c, setC] = useState('')
  return (
    <form className={cx('rounded-card border border-line bg-card px-4 py-4', className)} onSubmit={(e) => { e.preventDefault(); if (!c.trim()) return; st.setCode(c.trim()); setC(''); setTimeout(onSaved, 0) }}>
      <label htmlFor="codebox" className="block text-body font-semibold">{tr('Test access code', 'رمز التجربة')}</label>
      <p className="mt-1 text-meta text-ink-2">{tr('Your team gave you this code. Medora keeps it on this phone until you forget it in Settings.', 'أعطاك فريقك هذا الرمز. يحتفظ به ميدورا على هذا الهاتف حتى تحذفه من الإعدادات.')}</p>
      <input id="codebox" type="password" autoComplete="off" dir="ltr" value={c} onChange={(e) => setC(e.target.value)}
        className="mt-3 min-h-12 w-full rounded-xl border border-field bg-card px-4 text-body outline-none focus:border-mark" />
      <button type="submit" disabled={!c.trim()} className="mt-3 min-h-12 w-full rounded-full bg-accent px-5 text-body font-semibold text-white disabled:opacity-50">{tr('Save and continue', 'حفظ ومتابعة')}</button>
    </form>
  )
}
