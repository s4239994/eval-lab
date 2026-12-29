import { useCallback, useState, type ReactNode } from 'react'

// One floating tooltip per chart. Values lead, labels follow; series keyed by a short line.

export interface TipState {
  x: number
  y: number
  content: ReactNode
}

export function useTip() {
  const [tip, setTip] = useState<TipState | null>(null)
  const show = useCallback((e: { clientX: number; clientY: number }, content: ReactNode) => {
    setTip({ x: e.clientX, y: e.clientY, content })
  }, [])
  const showAt = useCallback((el: Element, content: ReactNode) => {
    const r = el.getBoundingClientRect()
    setTip({ x: r.left + r.width / 2, y: r.top, content })
  }, [])
  const hide = useCallback(() => setTip(null), [])
  return { tip, show, showAt, hide }
}

export function Tip({ tip }: { tip: TipState | null }) {
  if (!tip) return null
  const left = Math.min(tip.x + 14, (typeof window !== 'undefined' ? window.innerWidth : 1000) - 270)
  return (
    <div className="chart-tip" style={{ left, top: tip.y + 14 }} role="status">
      {tip.content}
    </div>
  )
}

export function TipRow({ color, value, label }: { color?: string; value: string; label: string }) {
  return (
    <div className="flex items-center gap-2 leading-5">
      {color && <span className="inline-block h-[2px] w-3 rounded" style={{ background: color }} />}
      <strong className="tabular-nums">{value}</strong>
      <span className="text-ink-2">{label}</span>
    </div>
  )
}

export function Legend({ items }: { items: { label: string; color: string; shape?: 'rect' | 'line' }[] }) {
  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-ink-2">
      {items.map((it) => (
        <span key={it.label} className="inline-flex items-center gap-1.5">
          {it.shape === 'line' ? (
            <span className="inline-block h-[2px] w-4 rounded" style={{ background: it.color }} />
          ) : (
            <span className="inline-block h-2.5 w-2.5 rounded-[2px]" style={{ background: it.color }} />
          )}
          {it.label}
        </span>
      ))}
    </div>
  )
}

export function ChartCard({
  title,
  subtitle,
  children,
  table,
  className = '',
}: {
  title: string
  subtitle?: ReactNode
  children: ReactNode
  table?: ReactNode
  className?: string
}) {
  const [asTable, setAsTable] = useState(false)
  return (
    <section className={`rounded-xl border border-line bg-card p-4 sm:p-5 ${className}`}>
      <div className="mb-3 flex items-start gap-3">
        <div className="min-w-0 flex-1">
          <h3 className="font-display text-lg leading-tight font-semibold">{title}</h3>
          {subtitle && <p className="mt-0.5 text-xs text-ink-2">{subtitle}</p>}
        </div>
        {table && (
          <button
            onClick={() => setAsTable((t) => !t)}
            className="shrink-0 rounded border border-line-2 px-2 py-0.5 text-[11px] text-ink-2 hover:text-ink"
            aria-pressed={asTable}
          >
            {asTable ? 'chart' : 'table'}
          </button>
        )}
      </div>
      {asTable && table ? <div className="overflow-x-auto">{table}</div> : children}
    </section>
  )
}

export function DataTable({ head, rows }: { head: string[]; rows: (string | number)[][] }) {
  return (
    <table className="w-full text-left text-xs">
      <thead>
        <tr className="border-b border-line text-ink-2">
          {head.map((h) => (
            <th key={h} className="py-1 pr-3 font-medium">
              {h}
            </th>
          ))}
        </tr>
      </thead>
      <tbody className="tabular-nums">
        {rows.map((r, i) => (
          <tr key={i} className="border-b border-line/60">
            {r.map((c, j) => (
              <td key={j} className="py-1 pr-3">
                {c}
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  )
}
