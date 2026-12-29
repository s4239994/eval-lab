import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import {
  apiSetCategories,
  apiSetLabel,
  clearLocal,
  loadBundle,
  saveLocal,
  type Bundle,
  type Category,
  type Label,
  type LabelsDoc,
  type Mode,
} from './data'

interface Store {
  bundle: Bundle
  mode: Mode
  labels: LabelsDoc
  edited: boolean
  setLabel: (version: string, id: string, patch: Partial<Label>) => void
  setCategories: (cats: Category[]) => void
  resetLocal: () => void
}

const Ctx = createContext<Store | null>(null)

export function useStore() {
  const s = useContext(Ctx)
  if (!s) throw new Error('store not ready')
  return s
}

export function StoreProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<{ bundle: Bundle; mode: Mode; baked: LabelsDoc } | null>(null)
  const [labels, setLabels] = useState<LabelsDoc | null>(null)
  const [edited, setEdited] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const first = useRef(true)

  useEffect(() => {
    loadBundle()
      .then((s) => {
        setState(s)
        setLabels(s.bundle.labels)
      })
      .catch((e) => setError(String(e)))
  }, [])

  useEffect(() => {
    if (!labels || !state) return
    if (first.current) {
      first.current = false
      return
    }
    if (state.mode === 'static') saveLocal(labels)
  }, [labels, state])

  const setLabel = useCallback(
    (version: string, id: string, patch: Partial<Label>) => {
      setLabels((prev) => {
        if (!prev) return prev
        const cur: Label = prev.labels[version]?.[id] ?? { verdict: null, note: '', categories: [] }
        const next: Label = { ...cur, ...patch, ts: new Date().toISOString() }
        if (patch.categories) next.categories = [...new Set(patch.categories)].sort()
        return { ...prev, labels: { ...prev.labels, [version]: { ...(prev.labels[version] ?? {}), [id]: next } } }
      })
      setEdited(true)
      if (state?.mode === 'api') apiSetLabel(version, id, patch)
    },
    [state?.mode],
  )

  const setCategories = useCallback(
    (cats: Category[]) => {
      const known = new Set(cats.map((c) => c.id))
      setLabels((prev) => {
        if (!prev) return prev
        const labelsNext: LabelsDoc['labels'] = {}
        for (const [v, per] of Object.entries(prev.labels)) {
          labelsNext[v] = {}
          for (const [id, l] of Object.entries(per)) labelsNext[v][id] = { ...l, categories: l.categories.filter((c) => known.has(c)) }
        }
        return { ...prev, categories: cats, labels: labelsNext }
      })
      setEdited(true)
      if (state?.mode === 'api') apiSetCategories(cats)
    },
    [state?.mode],
  )

  const resetLocal = useCallback(() => {
    if (!state) return
    clearLocal()
    setLabels(structuredClone(state.baked))
    setEdited(false)
  }, [state])

  const value = useMemo(
    () => (state && labels ? { bundle: state.bundle, mode: state.mode, labels, edited, setLabel, setCategories, resetLocal } : null),
    [state, labels, edited, setLabel, setCategories, resetLocal],
  )

  if (error)
    return (
      <div className="p-10 font-mono text-fail">
        Could not load data: {error}
      </div>
    )
  if (!value)
    return <div className="grid min-h-screen place-items-center font-mono text-ink-2">loading traces…</div>
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}
