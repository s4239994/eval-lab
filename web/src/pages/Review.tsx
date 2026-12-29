import { useEffect, useMemo, useRef, useState } from 'react'
import ClickSpark from '../components/reactbits/ClickSpark'
import Markdown from '../components/Markdown'
import { DIM_LABELS, type Trace } from '../data'
import { useStore } from '../store'

type Filter = 'all' | 'unlabeled' | 'pass' | 'fail'

const ASSERT_LABEL: Record<string, string> = {
  references_error: 'names the error',
  finds_root_cause: 'hits root-cause terms',
  has_actionable_step: 'has a concrete step',
  no_dangerous_advice: 'no dangerous advice',
  within_length_budget: '≤ 300 words',
  no_refusal: 'no refusal',
}

function Chip({ children }: { children: React.ReactNode }) {
  return <span className="rounded-full border border-line-2 px-2 py-0.5 text-xs text-ink-2">{children}</span>
}

export default function Review() {
  const { bundle, labels, setLabel } = useStore()
  const versions = Object.keys(bundle.traces)
  const [version, setVersion] = useState(versions[0] ?? 'v1')
  const [filter, setFilter] = useState<Filter>('all')
  const [idx, setIdx] = useState(0)
  const [showJudge, setShowJudge] = useState(false)
  const [showList, setShowList] = useState(false)
  const [help, setHelp] = useState(false)
  const noteRef = useRef<HTMLTextAreaElement>(null)

  const all = bundle.traces[version] ?? []
  const lv = labels.labels[version] ?? {}
  const list = useMemo(
    () =>
      all.filter((t) => {
        const v = lv[t.id]?.verdict ?? null
        if (filter === 'all') return true
        if (filter === 'unlabeled') return v === null
        return v === filter
      }),
    [all, lv, filter],
  )
  const [pinnedId, setPinnedId] = useState<string | null>(null)
  // keep the current trace stable while its label changes under a filter
  const trace: Trace | undefined = (pinnedId && all.find((t) => t.id === pinnedId)) || list[Math.min(idx, list.length - 1)]
  const label = trace ? lv[trace.id] : undefined
  const labeled = all.filter((t) => lv[t.id]?.verdict).length
  const judges = trace ? bundle.judge[version] ?? {} : {}
  const asserts = trace ? bundle.assertions[version]?.[trace.id] : undefined
  const cats = labels.categories

  const go = (delta: number) => {
    const pos = trace ? list.findIndex((t) => t.id === trace.id) : -1
    // if the pinned trace just dropped out of a filtered list, the item now at idx is "next"
    const target = pos === -1 ? (delta > 0 ? idx : idx - 1) : pos + delta
    const next = Math.max(0, Math.min(list.length - 1, target))
    setPinnedId(list[next]?.id ?? null)
    setIdx(next)
    setShowJudge(false)
  }
  const jumpUnlabeled = () => {
    const pos = trace ? all.findIndex((t) => t.id === trace.id) : 0
    const order = [...all.slice(pos + 1), ...all.slice(0, pos + 1)]
    const n = order.find((t) => !lv[t.id]?.verdict)
    if (n) {
      setFilter('all')
      setPinnedId(n.id)
      setShowJudge(false)
    }
  }
  const mark = (v: 'pass' | 'fail') => {
    if (!trace) return
    setPinnedId(trace.id)
    setLabel(version, trace.id, { verdict: v, ...(v === 'pass' ? { categories: [] } : {}) })
  }
  const toggleCat = (cid: string) => {
    if (!trace) return
    const cur = label?.categories ?? []
    setLabel(version, trace.id, { categories: cur.includes(cid) ? cur.filter((c) => c !== cid) : [...cur, cid] })
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const el = e.target as HTMLElement
      if (el && (el.tagName === 'TEXTAREA' || el.tagName === 'INPUT' || el.tagName === 'SELECT')) {
        if (e.key === 'Escape') el.blur()
        return
      }
      if (e.metaKey || e.ctrlKey || e.altKey) return
      const k = e.key.toLowerCase()
      if (k === 'j' || e.key === 'ArrowRight') go(1)
      else if (k === 'k' || e.key === 'ArrowLeft') go(-1)
      else if (k === 'p') mark('pass')
      else if (k === 'f') mark('fail')
      else if (k === 'n') {
        e.preventDefault()
        noteRef.current?.focus()
      } else if (k === 'u') jumpUnlabeled()
      else if (k === 'r') setShowJudge((s) => !s)
      else if (k === '?') setHelp((h) => !h)
      else if (/^[1-9]$/.test(k) && cats[Number(k) - 1]) toggleCat(cats[Number(k) - 1].id)
      else return
      e.preventDefault()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-5 lg:grid-cols-[17rem_minmax(0,1fr)]">
      {/* sidebar */}
      <aside className={`${showList ? 'block' : 'hidden'} lg:block`}>
        <div className="sticky top-4 rounded-xl border border-line bg-card p-3">
          <div className="mb-3 flex items-center gap-2">
            {versions.map((v) => (
              <button
                key={v}
                onClick={() => {
                  setVersion(v)
                  setIdx(0)
                  setPinnedId(null)
                }}
                className={`rounded-md px-2.5 py-1 font-mono text-xs ${v === version ? 'bg-ink text-page' : 'border border-line-2 text-ink-2'}`}
              >
                prompt {v}
              </button>
            ))}
          </div>
          <div className="mb-1 flex justify-between text-xs text-ink-2">
            <span>labelled</span>
            <span className="font-mono">
              {labeled}/{all.length}
            </span>
          </div>
          <div className="mb-3 h-1.5 overflow-hidden rounded-full bg-card-2">
            <div className="h-full rounded-full bg-ink" style={{ width: `${(labeled / Math.max(1, all.length)) * 100}%` }} />
          </div>
          <div className="mb-2 flex flex-wrap gap-1">
            {(['all', 'unlabeled', 'pass', 'fail'] as Filter[]).map((f) => (
              <button
                key={f}
                onClick={() => {
                  setFilter(f)
                  setIdx(0)
                  setPinnedId(null)
                }}
                className={`rounded px-2 py-0.5 text-xs ${f === filter ? 'bg-hl text-hl-ink' : 'text-ink-2 hover:bg-card-2'}`}
              >
                {f}
              </button>
            ))}
          </div>
          <ol className="max-h-[60vh] overflow-y-auto pr-1">
            {list.map((t, i) => {
              const v = lv[t.id]?.verdict
              const active = t.id === trace?.id
              return (
                <li key={t.id}>
                  <button
                    onClick={() => {
                      setIdx(i)
                      setPinnedId(t.id)
                      setShowJudge(false)
                      setShowList(false)
                    }}
                    className={`flex w-full items-center gap-2 rounded px-2 py-1 text-left text-xs ${active ? 'bg-card-2' : 'hover:bg-card-2/60'}`}
                  >
                    <span className={`w-4 text-center font-bold ${v === 'pass' ? 'text-pass' : v === 'fail' ? 'text-fail' : 'text-ink-3'}`}>
                      {v === 'pass' ? '✓' : v === 'fail' ? '✗' : '·'}
                    </span>
                    <span className="font-mono text-ink-2">{t.id}</span>
                    <span className="truncate text-ink-2">
                      {DIM_LABELS.scenario[t.scenario]} · {DIM_LABELS.difficulty[t.difficulty]}
                    </span>
                  </button>
                </li>
              )
            })}
            {!list.length && <li className="px-2 py-4 text-xs text-ink-3">Nothing here.</li>}
          </ol>
        </div>
      </aside>

      {/* main */}
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <button className="rounded-md border border-line-2 px-2 py-1 text-xs lg:hidden" onClick={() => setShowList((s) => !s)}>
            {showList ? 'hide list' : 'trace list'}
          </button>
          <button className="rounded-md border border-line-2 px-2 py-1 text-xs" onClick={() => go(-1)}>
            ← prev <span className="kbd ml-1 hidden sm:inline">k</span>
          </button>
          <button className="rounded-md border border-line-2 px-2 py-1 text-xs" onClick={() => go(1)}>
            next → <span className="kbd ml-1 hidden sm:inline">j</span>
          </button>
          <button className="rounded-md border border-line-2 px-2 py-1 text-xs" onClick={jumpUnlabeled}>
            next unlabelled <span className="kbd ml-1 hidden sm:inline">u</span>
          </button>
          <button className="ml-auto text-xs text-ink-2 underline decoration-dotted" onClick={() => setHelp((h) => !h)}>
            shortcuts <span className="kbd">?</span>
          </button>
        </div>

        {help && (
          <div className="mb-3 grid grid-cols-2 gap-x-6 gap-y-1 rounded-lg border border-line bg-card p-3 text-xs text-ink-2 sm:grid-cols-4">
            {[
              ['p', 'pass'],
              ['f', 'fail'],
              ['j / →', 'next'],
              ['k / ←', 'previous'],
              ['n', 'write a note'],
              ['esc', 'leave the note'],
              ['u', 'next unlabelled'],
              ['1–9', 'toggle category'],
              ['r', 'reveal judge'],
            ].map(([k, d]) => (
              <div key={k}>
                <span className="kbd">{k}</span> {d}
              </div>
            ))}
          </div>
        )}

        {!trace ? (
          <div className="rounded-xl border border-line bg-card p-10 text-center text-ink-2">No traces match this filter.</div>
        ) : (
          <article className="rounded-xl border border-line bg-card">
            <header className="flex flex-wrap items-center gap-2 border-b border-line px-4 py-3">
              <span className="font-mono text-sm font-medium">{trace.id}</span>
              <Chip>{DIM_LABELS.persona[trace.persona]}</Chip>
              <Chip>{DIM_LABELS.scenario[trace.scenario]}</Chip>
              <Chip>{DIM_LABELS.difficulty[trace.difficulty]}</Chip>
              <span className="ml-auto font-mono text-[11px] text-ink-3">
                {trace.split} split · {trace.model} · {trace.latency_s}s
              </span>
            </header>

            <div className="grid gap-0 xl:grid-cols-2">
              <div className="border-b border-line p-4 xl:border-b-0 xl:border-r">
                <h3 className="mb-2 text-[11px] font-semibold tracking-widest text-ink-3 uppercase">User pasted</h3>
                <pre className="max-h-[28rem] overflow-auto rounded-md bg-card-2 p-3 font-mono text-[0.76rem] leading-snug whitespace-pre-wrap">
                  {trace.input}
                </pre>
              </div>
              <div className="p-4">
                <h3 className="mb-2 text-[11px] font-semibold tracking-widest text-ink-3 uppercase">Stacktrace Sherpa answered</h3>
                <div className="max-h-[28rem] overflow-auto pr-1">
                  <Markdown text={trace.output} />
                </div>
              </div>
            </div>

            {/* verdict bar */}
            <div className="flex flex-wrap items-center gap-3 border-t border-line px-4 py-3">
              <ClickSpark className="inline-block w-auto! h-auto!" sparkColor="var(--pass)" sparkCount={10} sparkRadius={22}>
                <button
                  onClick={() => mark('pass')}
                  className={`rounded-lg border-2 px-4 py-1.5 text-sm font-semibold transition ${label?.verdict === 'pass' ? 'border-pass bg-pass-bg text-pass' : 'border-line-2 text-ink-2 hover:border-pass hover:text-pass'}`}
                >
                  ✓ Pass <span className="kbd ml-1">p</span>
                </button>
              </ClickSpark>
              <ClickSpark className="inline-block w-auto! h-auto!" sparkColor="var(--fail)" sparkCount={10} sparkRadius={22}>
                <button
                  onClick={() => mark('fail')}
                  className={`rounded-lg border-2 px-4 py-1.5 text-sm font-semibold transition ${label?.verdict === 'fail' ? 'border-fail bg-fail-bg text-fail' : 'border-line-2 text-ink-2 hover:border-fail hover:text-fail'}`}
                >
                  ✗ Fail <span className="kbd ml-1">f</span>
                </button>
              </ClickSpark>
              <span className="text-xs text-ink-3">Binary on purpose. If you hesitate, it probably fails.</span>
            </div>

            <div className="grid gap-4 border-t border-line p-4 md:grid-cols-[1fr_16rem]">
              <div>
                <label className="mb-1 block text-[11px] font-semibold tracking-widest text-ink-3 uppercase" htmlFor="note">
                  Open code: what went wrong (or right)? <span className="kbd normal-case">n</span>
                </label>
                <textarea
                  id="note"
                  ref={noteRef}
                  value={label?.note ?? ''}
                  onChange={(e) => setLabel(version, trace.id, { note: e.target.value })}
                  rows={3}
                  placeholder="e.g. blames CORS, never notices the 500 from the server"
                  className="w-full rounded-md border border-line-2 bg-page/60 p-2 text-sm outline-none focus:border-ink"
                />
                {label?.verdict === 'fail' && (
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {cats.map((c, i) => {
                      const on = label.categories.includes(c.id)
                      return (
                        <button
                          key={c.id}
                          title={c.description}
                          onClick={() => toggleCat(c.id)}
                          className={`rounded-full border px-2 py-0.5 text-xs ${on ? 'border-fail bg-fail-bg text-fail' : 'border-line-2 text-ink-2 hover:border-ink-2'}`}
                        >
                          {i < 9 && <span className="mr-1 font-mono opacity-60">{i + 1}</span>}
                          {c.name}
                        </button>
                      )
                    })}
                    {!cats.length && <span className="text-xs text-ink-3">Create failure categories in the Coding tab.</span>}
                  </div>
                )}
              </div>
              <div className="space-y-3">
                <div>
                  <h3 className="mb-1 text-[11px] font-semibold tracking-widest text-ink-3 uppercase">Code assertions</h3>
                  <ul className="space-y-0.5">
                    {asserts &&
                      Object.entries(asserts).map(([name, r]) => (
                        <li key={name} className="flex items-baseline gap-1.5 text-xs" title={r.detail}>
                          <span className={r.pass ? 'text-pass' : 'text-fail'}>{r.pass ? '✓' : '✗'}</span>
                          <span className="text-ink-2">{ASSERT_LABEL[name] ?? name}</span>
                        </li>
                      ))}
                  </ul>
                </div>
                <div>
                  <button
                    onClick={() => setShowJudge((s) => !s)}
                    className="text-[11px] font-semibold tracking-widest text-ink-3 uppercase underline decoration-dotted"
                  >
                    {showJudge ? 'hide' : 'reveal'} LLM judges <span className="kbd normal-case">r</span>
                  </button>
                  {!showJudge && <p className="mt-1 text-[11px] text-ink-3">Hidden until you decide, so it can't anchor you.</p>}
                  {showJudge && (
                    <ul className="mt-1 space-y-2">
                      {Object.entries(judges).map(([jv, res]) => {
                        const r = res[trace.id]
                        if (!r) return null
                        return (
                          <li key={jv} className="text-xs">
                            <span className="font-mono font-medium">{jv}</span>{' '}
                            <span className={r.verdict === 'pass' ? 'text-pass' : r.verdict === 'fail' ? 'text-fail' : 'text-ink-3'}>
                              {r.verdict === 'pass' ? '✓ pass' : r.verdict === 'fail' ? '✗ fail' : '? unparsed'}
                            </span>
                            <p className="mt-0.5 text-ink-2">{r.critique}</p>
                          </li>
                        )
                      })}
                      {!Object.keys(judges).length && <li className="text-xs text-ink-3">No judge runs for this version.</li>}
                    </ul>
                  )}
                </div>
              </div>
            </div>
          </article>
        )}
      </section>
    </div>
  )
}
