import { useMemo, useState } from 'react'
import BarList from '../charts/BarList'
import { DIM_LABELS, slug, type Category } from '../data'
import { useStore } from '../store'

// Axial coding: turn free-text failure notes (open codes) into a handful of named
// failure categories, then count them. The chart updates as you assign.

export default function Coding() {
  const { bundle, labels, setLabel, setCategories } = useStore()
  const versions = Object.keys(bundle.traces)
  const [version, setVersion] = useState(versions[0] ?? 'v1')
  const [show, setShow] = useState<'uncoded' | 'all'>('all')
  const [draft, setDraft] = useState({ name: '', description: '' })
  const [editing, setEditing] = useState<string | null>(null)

  const traces = bundle.traces[version] ?? []
  const lv = labels.labels[version] ?? {}
  const cats = labels.categories
  const fails = traces.filter((t) => lv[t.id]?.verdict === 'fail')
  const uncoded = fails.filter((t) => !(lv[t.id]?.categories ?? []).length)
  const rows = show === 'uncoded' ? uncoded : fails

  const counts = useMemo(() => {
    const c: Record<string, number> = Object.fromEntries(cats.map((x) => [x.id, 0]))
    for (const t of fails) for (const id of lv[t.id]?.categories ?? []) c[id] = (c[id] ?? 0) + 1
    return c
  }, [cats, fails, lv])

  const chartData = cats
    .map((c) => ({ key: c.id, label: c.name, value: counts[c.id] ?? 0, hint: c.description }))
    .sort((a, b) => b.value - a.value)

  const addCat = () => {
    const name = draft.name.trim()
    if (!name) return
    let id = slug(name)
    while (cats.some((c) => c.id === id)) id += '-2'
    setCategories([...cats, { id, name, description: draft.description.trim() }])
    setDraft({ name: '', description: '' })
  }
  const updateCat = (c: Category) => setCategories(cats.map((x) => (x.id === c.id ? c : x)))
  const removeCat = (id: string) => {
    if (confirm('Delete this category? It will be removed from every trace.')) setCategories(cats.filter((c) => c.id !== id))
  }

  return (
    <div className="grid grid-cols-[minmax(0,1fr)] gap-5 lg:grid-cols-[minmax(0,1fr)_24rem]">
      <section className="min-w-0">
        <div className="mb-3 flex flex-wrap items-center gap-2">
          {versions.map((v) => (
            <button
              key={v}
              onClick={() => setVersion(v)}
              className={`rounded-md px-2.5 py-1 font-mono text-xs ${v === version ? 'bg-ink text-page' : 'border border-line-2 text-ink-2'}`}
            >
              prompt {v}
            </button>
          ))}
          <span className="mx-1 text-ink-3">|</span>
          {(['all', 'uncoded'] as const).map((s) => (
            <button
              key={s}
              onClick={() => setShow(s)}
              className={`rounded px-2 py-0.5 text-xs ${s === show ? 'bg-hl text-hl-ink' : 'text-ink-2 hover:bg-card-2'}`}
            >
              {s === 'all' ? `all failures (${fails.length})` : `not yet coded (${uncoded.length})`}
            </button>
          ))}
        </div>
        <ul className="space-y-2">
          {rows.map((t) => {
            const l = lv[t.id]
            return (
              <li key={t.id} className="rounded-lg border border-line bg-card p-3">
                <div className="mb-1 flex flex-wrap items-center gap-2 text-xs text-ink-3">
                  <span className="font-mono text-ink-2">{t.id}</span>
                  <span>
                    {DIM_LABELS.persona[t.persona]} · {DIM_LABELS.scenario[t.scenario]} · {DIM_LABELS.difficulty[t.difficulty]}
                  </span>
                </div>
                <p className="mb-2 text-sm">{l?.note || <span className="text-ink-3 italic">no note written</span>}</p>
                <div className="flex flex-wrap gap-1.5">
                  {cats.map((c) => {
                    const on = l?.categories.includes(c.id)
                    return (
                      <button
                        key={c.id}
                        title={c.description}
                        onClick={() =>
                          setLabel(version, t.id, {
                            categories: on ? l!.categories.filter((x) => x !== c.id) : [...(l?.categories ?? []), c.id],
                          })
                        }
                        className={`rounded-full border px-2 py-0.5 text-xs ${on ? 'border-fail bg-fail-bg text-fail' : 'border-line-2 text-ink-2 hover:border-ink-2'}`}
                      >
                        {c.name}
                      </button>
                    )
                  })}
                </div>
              </li>
            )
          })}
          {!rows.length && (
            <li className="rounded-lg border border-dashed border-line-2 p-8 text-center text-sm text-ink-3">
              {fails.length ? 'Every failure has a category. Nice.' : 'No failed traces yet. Label some in Review first.'}
            </li>
          )}
        </ul>
      </section>

      <aside className="space-y-4">
        <div className="rounded-xl border border-line bg-card p-4">
          <h2 className="font-display text-lg font-semibold">Failure modes, counted</h2>
          <p className="mb-3 text-xs text-ink-2">
            Failed traces in prompt {version} per category. A trace can sit in more than one.
          </p>
          {chartData.length ? (
            <BarList data={chartData} total={fails.length} unit="failed traces" />
          ) : (
            <p className="text-sm text-ink-3">Add a category below to start counting.</p>
          )}
        </div>

        <div className="rounded-xl border border-line bg-card p-4">
          <h2 className="mb-2 font-display text-lg font-semibold">Categories</h2>
          <ul className="mb-3 space-y-2">
            {cats.map((c, i) => (
              <li key={c.id} className="text-sm">
                {editing === c.id ? (
                  <div className="space-y-1">
                    <input
                      className="w-full rounded border border-line-2 bg-page/60 px-2 py-1 text-sm"
                      value={c.name}
                      onChange={(e) => updateCat({ ...c, name: e.target.value })}
                    />
                    <textarea
                      className="w-full rounded border border-line-2 bg-page/60 px-2 py-1 text-xs"
                      rows={2}
                      value={c.description}
                      onChange={(e) => updateCat({ ...c, description: e.target.value })}
                    />
                    <button className="text-xs underline" onClick={() => setEditing(null)}>
                      done
                    </button>
                  </div>
                ) : (
                  <div className="flex items-start gap-2">
                    <span className="kbd mt-0.5">{i + 1}</span>
                    <div className="min-w-0 flex-1">
                      <div className="font-medium">{c.name}</div>
                      {c.description && <div className="text-xs text-ink-2">{c.description}</div>}
                    </div>
                    <button className="text-xs text-ink-3 hover:text-ink" onClick={() => setEditing(c.id)}>
                      edit
                    </button>
                    <button className="text-xs text-ink-3 hover:text-fail" onClick={() => removeCat(c.id)}>
                      ✕
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ul>
          <div className="space-y-1.5 border-t border-line pt-3">
            <input
              placeholder="New category, e.g. Misses the buried error"
              className="w-full rounded border border-line-2 bg-page/60 px-2 py-1 text-sm"
              value={draft.name}
              onChange={(e) => setDraft({ ...draft, name: e.target.value })}
              onKeyDown={(e) => e.key === 'Enter' && addCat()}
            />
            <input
              placeholder="What counts (optional)"
              className="w-full rounded border border-line-2 bg-page/60 px-2 py-1 text-xs"
              value={draft.description}
              onChange={(e) => setDraft({ ...draft, description: e.target.value })}
              onKeyDown={(e) => e.key === 'Enter' && addCat()}
            />
            <button onClick={addCat} className="rounded-md bg-ink px-3 py-1 text-xs text-page">
              add category
            </button>
          </div>
        </div>
      </aside>
    </div>
  )
}
