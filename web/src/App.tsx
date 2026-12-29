import { useEffect, useState } from 'react'
import DecryptedText from './components/reactbits/DecryptedText'
import { downloadJson } from './data'
import Coding from './pages/Coding'
import Report from './pages/Report'
import Review from './pages/Review'
import { useStore } from './store'

const TABS = [
  { id: 'review', n: '1', label: 'Look at traces', hint: 'pass / fail + notes' },
  { id: 'coding', n: '2', label: 'Code failures', hint: 'notes → categories' },
  { id: 'report', n: '3', label: 'Measure', hint: 'judge, assertions, before/after' },
] as const
type Tab = (typeof TABS)[number]['id']

const fromHash = (): Tab => {
  const h = window.location.hash.replace('#', '')
  return (TABS.find((t) => t.id === h)?.id ?? 'report') as Tab
}

export default function App() {
  const { mode, labels, edited, resetLocal } = useStore()
  const [tab, setTab] = useState<Tab>(fromHash)
  useEffect(() => {
    const on = () => setTab(fromHash())
    window.addEventListener('hashchange', on)
    return () => window.removeEventListener('hashchange', on)
  }, [])

  return (
    <div className="mx-auto max-w-7xl overflow-x-clip px-4 pb-16 sm:px-6">
      <header className="flex flex-wrap items-end gap-x-6 gap-y-2 pt-8 pb-5">
        <div>
          <h1 className="font-display text-4xl font-bold tracking-tight sm:text-5xl">
            <DecryptedText text="eval-lab" animateOn="view" speed={45} maxIterations={14} sequential revealDirection="start" characters="✓✗PASFIL01" />
          </h1>
          <p className="mt-1 max-w-xl text-sm text-ink-2">
            Error analysis, assertions and an LLM judge that has to earn its place, run on a small app that explains error
            messages (<span className="font-mono text-xs">llama3.2:3b</span>). Hamel Husain's method, with real data.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs sm:ml-auto">
          <span
            className={`rounded-full px-2 py-0.5 font-mono ${mode === 'api' ? 'bg-pass-bg text-pass' : 'bg-card-2 text-ink-2'}`}
            title={mode === 'api' ? 'Labels are saved to data/labels.json' : 'Labels are saved in this browser only'}
          >
            {mode === 'api' ? '● live: saving to labels.json' : '○ static demo: labels stay in your browser'}
          </span>
          {mode === 'static' && (
            <>
              <button className="underline decoration-dotted" onClick={() => downloadJson('labels.json', labels)}>
                export labels
              </button>
              {edited && (
                <button className="underline decoration-dotted" onClick={resetLocal}>
                  reset to committed labels
                </button>
              )}
            </>
          )}
        </div>
      </header>

      <nav className="mb-6 grid grid-cols-3 gap-2" aria-label="Workflow">
        {TABS.map((t) => (
          <a
            key={t.id}
            href={`#${t.id}`}
            className={`group min-w-0 rounded-xl border px-2.5 py-2 transition sm:px-4 ${tab === t.id ? 'border-ink bg-card shadow-[3px_3px_0_var(--ink)]' : 'border-line bg-card/60 hover:border-line-2'}`}
          >
            <div className="flex items-baseline gap-2">
              <span className={`font-display text-xl font-bold ${tab === t.id ? 'text-fail' : 'text-ink-3'}`}>{t.n}</span>
              <span className="truncate text-xs font-semibold sm:text-sm">{t.label}</span>
            </div>
            <div className="hidden text-xs text-ink-3 sm:block">{t.hint}</div>
          </a>
        ))}
      </nav>

      <main>
        {tab === 'review' && <Review />}
        {tab === 'coding' && <Coding />}
        {tab === 'report' && <Report />}
      </main>

      <footer className="mt-12 border-t border-line pt-4 text-xs text-ink-3">
        Labels in this demo were made by Claude acting as a careful human reviewer (see README).{' '}
        <a className="underline" href="https://github.com/s4239994/eval-lab">
          github.com/s4239994/eval-lab
        </a>
      </footer>
    </div>
  )
}
