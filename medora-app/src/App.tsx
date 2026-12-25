import { useEffect } from 'react'
import { AddSheet, BackHeader, OfflineBar, Page, PersonSheet, TabBar, Toast } from './chrome'
import { SettingsProvider, useSettings, useT } from './i18n'
import { NavProvider, QuestionsProvider, useNav } from './nav'
import { StoreProvider, useStore } from './store'
import { DeleteAccount, Export, FamilyAdd, FamilyMember, FirstRun, Help, Lock, Notifications, Privacy, Security, Settings, TestBuild, useAutoLock } from './screens/Account'
import { AddReview, AddSource, CheckRead, JobScreen, useSharedFiles, useResumeJobs } from './screens/Add'
import { Ask, AskHistory } from './screens/Ask'
import { BriefNew, Briefs, BriefView } from './screens/Brief'
import { Allergies, ApptEdit, Appts, DocDetail, MedDetail, MedEdit, Summary } from './screens/Docs'
import { Home } from './screens/Home'
import { LabDetail } from './screens/LabDetail'
import { Records } from './screens/Records'
import { Consent, Recording, Typed, VisitDetail, Visits } from './screens/Visits'
import { Button } from './ui'
import { Crash } from './Crash'

function Missing() {
  const { tr } = useT()
  const nav = useNav()
  return <><BackHeader label={tr('Back', 'رجوع')} /><Page><h1 className="text-h1 font-semibold">{tr('This screen isn’t here', 'هذه الشاشة غير موجودة')}</h1><Button className="mt-6 w-full" onClick={() => nav.setTab('home')}>{tr('Go to Home', 'الذهاب إلى الرئيسية')}</Button></Page></>
}

function Screen() {
  const { route: r } = useNav()
  const id = r.id ?? ''
  switch (r.name) {
    case 'home': return <Home />
    case 'records': return <Records seg={r.seg ?? 'labs'} />
    case 'lab': return <LabDetail id={id} />
    case 'doc': return <DocDetail id={id} from={r.from} />
    case 'med': return <MedDetail id={id} />
    case 'med-edit': return <MedEdit id={r.id} />
    case 'allergies': return <Allergies />
    case 'appts': return <Appts id={r.id} />
    case 'appt-edit': return <ApptEdit id={r.id} />
    case 'summary': return <Summary />
    case 'add': return <AddSource src={id} />
    case 'add-review': return <AddReview />
    case 'job': return <JobScreen id={id} />
    case 'check': return <CheckRead id={id} />
    case 'visits': return <Visits />
    case 'consent': return <Consent />
    case 'recording': return <Recording id={id} />
    case 'typed': return <Typed doctor={r.id} />
    case 'visit': return <VisitDetail id={id} />
    case 'ask': return <Ask />
    case 'ask-history': return <AskHistory />
    case 'brief-new': return <BriefNew appt={r.id} from={r.from} />
    case 'brief': return <BriefView id={id} />
    case 'briefs': return <Briefs />
    case 'notifications': return <Notifications />
    case 'settings': return <Settings />
    case 'privacy': return <Privacy />
    case 'security': return <Security />
    case 'export': return <Export />
    case 'delete': return <DeleteAccount />
    case 'testbuild': return <TestBuild />
    case 'help': return <Help id={r.id} />
    case 'family-add': return <FamilyAdd />
    case 'family': return <FamilyMember id={id} />
    default: return <Missing />
  }
}

function Shell() {
  const { sheet } = useNav()
  const st = useStore()
  const { s, set } = useSettings()
  useSharedFiles()
  useAutoLock()
  useResumeJobs()
  // The open record must belong to someone who is still in the account.
  useEffect(() => { if (!st.people.some((p) => p.id === s.person)) set({ person: (st.people[0]?.id ?? 'nadia') as never }) }, [st.people, s.person, set])
  if (st.account.stage !== 'ready') return <div className="min-h-dvh bg-page"><FirstRun /></div>
  if (st.account.locked) return <div className="min-h-dvh bg-page"><Lock /></div>
  return (
    <div className="min-h-dvh bg-page">
      <OfflineBar />
      <Screen />
      <TabBar />
      <Toast />
      {sheet === 'add' && <AddSheet />}
      {sheet === 'person' && <PersonSheet />}
    </div>
  )
}

export default function App() {
  return (
    <SettingsProvider>
      <StoreProvider>
        <NavProvider>
          <QuestionsProvider>
            <Crash><Shell /></Crash>
          </QuestionsProvider>
        </NavProvider>
      </StoreProvider>
    </SettingsProvider>
  )
}
