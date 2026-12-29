// Data layer: talks to the FastAPI backend when it is there, otherwise runs fully
// static from the baked bundle with labels kept in localStorage (GitHub Pages demo).

export type Verdict = 'pass' | 'fail'

export interface Trace {
  id: string
  persona: string
  scenario: string
  difficulty: string
  snippet_id: string
  input: string
  output: string
  split: 'train' | 'dev' | 'test'
  version: string
  model: string
  latency_s: number
}

export interface Label {
  verdict: Verdict | null
  note: string
  categories: string[]
  ts?: string
}

export interface Category {
  id: string
  name: string
  description: string
}

export interface LabelsDoc {
  reviewer: string
  categories: Category[]
  labels: Record<string, Record<string, Label>>
}

export interface AssertionResult {
  pass: boolean
  detail: string
}

export interface JudgeResult {
  critique: string
  verdict: Verdict | null
}

export interface ConfusionM {
  tp: number
  fn: number
  fp: number
  tn: number
  n: number
  tpr: number | null
  tnr: number | null
  agreement: number | null
  kappa: number | null
  unparsed?: number
}

export interface DimRow {
  value: string
  n: number
  pass: number
  rate: number | null
}

export interface VersionReport {
  n_traces: number
  n_labeled: number
  human_pass_rate: number | null
  categories: Record<string, number>
  per_dimension: Record<string, DimRow[]>
  assertions: {
    rates: Record<string, number>
    all_pass_rate: number
    vs_human: ConfusionM | null
    per_assertion_vs_human: Record<string, ConfusionM | null>
  }
  judge: {
    version: string
    n: number
    raw_pass_rate: number | null
    per_dimension: Record<string, DimRow[]> | null
    corrected_pass_rate?: number | null
    corrected_ci?: [number, number] | null
  }
}

export interface Report {
  versions: Record<string, VersionReport>
  categories: Category[]
  assertion_names: string[]
  prompts: Record<string, string>
  final_judge: string
  judge_prompts: Record<string, { note: string }>
  alignment?: {
    positive_class: string
    history: { version: string; note: string; model: string; splits: Record<string, ConfusionM> }[]
  }
}

export interface Bundle {
  traces: Record<string, Trace[]>
  assertions: Record<string, Record<string, Record<string, AssertionResult>>>
  judge: Record<string, Record<string, Record<string, JudgeResult>>>
  labels: LabelsDoc
  report: Report
}

export type Mode = 'api' | 'static'

const LS_KEY = 'eval-lab:labels:v1'

async function probeApi(): Promise<boolean> {
  try {
    const ctl = new AbortController()
    const t = setTimeout(() => ctl.abort(), 1200)
    const r = await fetch('/api/health', { signal: ctl.signal })
    clearTimeout(t)
    if (!r.ok) return false
    const j = await r.json()
    return j?.mode === 'api'
  } catch {
    return false
  }
}

export async function loadBundle(): Promise<{ bundle: Bundle; mode: Mode; baked: LabelsDoc }> {
  if (await probeApi()) {
    const bundle: Bundle = await (await fetch('/api/bundle')).json()
    return { bundle, mode: 'api', baked: bundle.labels }
  }
  const bundle: Bundle = await (await fetch(`${import.meta.env.BASE_URL}data/bundle.json`)).json()
  const baked = structuredClone(bundle.labels)
  try {
    const saved = localStorage.getItem(LS_KEY)
    if (saved) bundle.labels = JSON.parse(saved)
  } catch {
    /* private mode etc. - fall back to baked labels */
  }
  return { bundle, mode: 'static', baked }
}

export function saveLocal(doc: LabelsDoc) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify(doc))
  } catch {
    /* ignore */
  }
}

export function clearLocal() {
  try {
    localStorage.removeItem(LS_KEY)
  } catch {
    /* ignore */
  }
}

export async function apiSetLabel(version: string, trace_id: string, patch: Partial<Label>) {
  await fetch('/api/label', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ version, trace_id, ...patch }),
  })
}

export async function apiSetCategories(cats: Category[]) {
  await fetch('/api/categories', {
    method: 'PUT',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify(cats),
  })
}

export async function apiReport(): Promise<Report> {
  return (await fetch('/api/report')).json()
}

export function downloadJson(name: string, data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
  const a = document.createElement('a')
  a.href = URL.createObjectURL(blob)
  a.download = name
  a.click()
  setTimeout(() => URL.revokeObjectURL(a.href), 1000)
}

export const pct = (x: number | null | undefined, digits = 0) =>
  x == null ? '–' : `${(x * 100).toFixed(digits)}%`

export const slug = (s: string) =>
  s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 40) || 'category'

export const DIM_LABELS: Record<string, Record<string, string>> = {
  persona: { student: 'Student', switcher: 'Career switcher', senior: 'Senior eng', datasci: 'Data scientist' },
  scenario: { python: 'Python', javascript: 'JS / React', git: 'git', sql: 'SQL', docker: 'Docker', packaging: 'pip / npm' },
  difficulty: { clean: 'Clean', noisy: 'Noisy log', misleading: 'Misleading' },
}
