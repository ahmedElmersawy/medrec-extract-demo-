import { Check, ExternalLink, MessageSquarePlus, TriangleAlert } from 'lucide-react'
import { RangeBar, TrendChart } from '../charts'
import { BackHeader, Page } from '../chrome'
import { MEASURES_SOURCE } from '../data'
import { useT } from '../i18n'
import { useNav, useQuestions } from '../nav'
import { useStore } from '../store'
import { Button, Card, Notice, RangeText, SectionHead, StatusTag, usePerson, Val } from '../ui'
import { ChangeLine } from './Records'

export function LabDetail({ id }: { id: string }) {
  const { t, fmt, l, lx, lang, tr } = useT()
  const nav = useNav()
  const q = useQuestions()
  const st = useStore()
  const { p, self, short } = usePerson()
  const r = st.results(p.id).find((x) => x.id === id)
  if (!r) return <><BackHeader label={t.segLabs} /><Page><p className="text-body">{tr('This result is no longer in the record.', 'لم تعد هذه النتيجة في السجل.')}</p></Page></>
  const doc = st.docs.find((d) => d.id === r.doc)
  const next = st.appts.filter((a) => a.person === p.id).sort((a, b) => a.date.localeCompare(b.date))[0]
  const asked = q.has(r.id)
  const qText = tr(`What does my ${r.en} result of ${fmt.num(r.value, r.dp)} ${r.unit} mean for me?`, `ماذا تعني نتيجة ${l(r.name)} عندي (${fmt.num(r.value, r.dp)} ${r.unit})؟`)
  const toggle = () => {
    if (asked) { q.remove(r.id); return }
    q.add({ id: 'q-' + r.id, text: qText, from: r.id })
    nav.showToast(next ? t.addedQ(lx(next.doctor), fmt.dayMonth(next.date)) : tr('Added to your questions', 'أُضيف إلى أسئلتك'), () => q.remove(r.id))
  }
  return (
    <>
      <BackHeader label={t.segLabs} />
      <Page>
        {r.critical && <div className="mb-4"><Notice tone="err" icon={TriangleAlert} title={t.critical}>{tr('The lab marked this result critical. Call your doctor or the lab today. If you feel unwell, call emergency services.', 'علّم المختبر هذه النتيجة بأنها حرجة. اتصل بطبيبك أو بالمختبر اليوم. إن شعرت بتوعك فاتصل بالطوارئ.')}</Notice></div>}
        <h1 className="text-h1 font-semibold">{l(r.name)}</h1>
        {lang === 'ar' && r.name.ar !== r.en && <bdi dir="ltr" className="block text-meta text-ink-2">{r.en}</bdi>}
        {doc && <p className="mt-1 text-meta text-ink-2">{l(doc.source)} · {fmt.date(doc.date)}</p>}

        <p className="mt-5 text-value font-semibold"><Val v={r.value} unit={r.unit} digits={r.dp} /></p>
        <div className="mt-2"><StatusTag r={r} /></div>
        {Object.keys(r.range).length > 0 && <RangeBar value={r.value} range={r.range} unit={r.unit} dp={r.dp} />}
        <p className="text-body">{t.labRange}: <b className="font-semibold">{Object.keys(r.range).length ? <RangeText r={r.range} unit={r.unit} /> : tr('not printed on the report', 'غير مطبوع في التقرير')}</b></p>

        <SectionHead title={t.changeSince} />
        {r.history.length > 1 ? (
          <Card className="px-4 py-4">
            <ChangeLine r={r} since="prev" />
            <div className="mt-4"><TrendChart points={r.history} range={r.range} unit={r.unit} name={r.en} dp={r.dp} /></div>
          </Card>
        ) : <p className="text-body text-ink-2">{t.noEarlier(self, short)}</p>}

        {lx(r.measures) && (
          <>
            <SectionHead title={t.measures} />
            <Card className="px-4 py-4">
              <p className="text-body">{lx(r.measures)}</p>
              <p className="mt-2 text-meta text-ink-2">{t.measuresSource(MEASURES_SOURCE)}</p>
            </Card>
          </>
        )}

        <SectionHead title={t.whereFrom} />
        <Card className="px-4 py-4">
          <p className="text-meta text-ink-2">{t.printedLine}</p>
          <bdi dir="ltr" className="num mt-1 block whitespace-pre-wrap rounded-lg bg-page px-3 py-2 text-meta">{r.line}</bdi>
          {doc && <p className="mt-3 text-meta text-ink-2">{l(doc.title)} · {t.source(l(doc.source), fmt.int(r.page))}</p>}
          {doc && <Button icon={ExternalLink} className="mt-3 w-full" onClick={() => nav.go({ name: 'doc', id: doc.id, from: r.id })}>{t.openReport}</Button>}
        </Card>

        <div className="mt-8">
          {asked
            ? <Button icon={Check} className="w-full" onClick={toggle}>{t.inQ}</Button>
            : <Button variant="primary" icon={MessageSquarePlus} className="w-full" onClick={toggle}>{t.addQ}</Button>}
        </div>
      </Page>
    </>
  )
}
