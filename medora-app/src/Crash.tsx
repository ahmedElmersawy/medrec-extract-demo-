import { Component, type ReactNode } from 'react'

// If a screen fails, show a plain message and a way back instead of a blank page.
// Nothing about the error or the record is sent anywhere.
export class Crash extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() { return { failed: true } }
  render() {
    if (!this.state.failed) return this.props.children
    const ar = document.documentElement.lang === 'ar'
    return (
      <main className="mx-auto flex min-h-dvh max-w-[480px] flex-col justify-center bg-page px-6" dir={ar ? 'rtl' : 'ltr'}>
        <h1 className="text-h1 font-semibold text-ink">{ar ? 'حدث خطأ في هذه الشاشة' : 'Something went wrong on this screen'}</h1>
        <p className="mt-3 text-body text-ink-2">{ar ? 'سجلك محفوظ على هذا الهاتف. أعد فتح ميدورا للمتابعة.' : 'Your record is still saved on this phone. Open Medora again to carry on.'}</p>
        <button type="button" onClick={() => { location.href = '/' }} className="mt-8 min-h-12 w-full rounded-full bg-accent px-6 text-body font-semibold text-white">
          {ar ? 'فتح ميدورا مرة أخرى' : 'Open Medora again'}
        </button>
      </main>
    )
  }
}
