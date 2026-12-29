import { Tip, TipRow, useTip } from './Tooltip'

// Single-series horizontal bars (no legend needed - the card title names the series).
// <=24px thick, 4px rounded data end, square at the baseline, value at the tip.

export interface BarDatum {
  key: string
  label: string
  value: number
  hint?: string
}

export default function BarList({
  data,
  total,
  unit = '',
  max,
  format = (v: number) => String(v),
  color = 'var(--s1)',
}: {
  data: BarDatum[]
  total?: number
  unit?: string
  max?: number
  format?: (v: number) => string
  color?: string
}) {
  const { tip, show, hide } = useTip()
  const top = max ?? Math.max(1, ...data.map((d) => d.value))
  return (
    <div className="space-y-2">
      {data.map((d) => {
        const w = (d.value / top) * 100
        const content = (
          <>
            <TipRow color={color} value={format(d.value)} label={unit} />
            {total ? <div className="text-ink-2">{Math.round((d.value / total) * 100)}% of {total}</div> : null}
            <div className="mt-0.5 font-medium">{d.label}</div>
            {d.hint && <div className="text-ink-2">{d.hint}</div>}
          </>
        )
        return (
          <div
            key={d.key}
            tabIndex={0}
            className="group cursor-default outline-none"
            onPointerMove={(e) => show(e, content)}
            onPointerLeave={hide}
            onFocus={(e) => show({ clientX: e.currentTarget.getBoundingClientRect().left, clientY: e.currentTarget.getBoundingClientRect().bottom }, content)}
            onBlur={hide}
          >
            <div className="mb-0.5 text-xs text-ink-2 group-hover:text-ink group-focus:text-ink">{d.label}</div>
            <div className="relative h-[18px] pr-12">
              <div className="relative h-full">
                <div
                  className="absolute inset-y-0 left-0 rounded-r-[4px] transition-[filter] group-hover:brightness-110"
                  style={{ width: `${Math.max(w, d.value ? 0.8 : 0)}%`, background: color }}
                />
                <span
                  className="absolute top-1/2 -translate-y-1/2 pl-1.5 text-xs font-medium tabular-nums"
                  style={{ left: `${w}%` }}
                >
                  {format(d.value)}
                </span>
              </div>
            </div>
          </div>
        )
      })}
      <Tip tip={tip} />
    </div>
  )
}
