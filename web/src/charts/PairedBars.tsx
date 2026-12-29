import { Legend, Tip, TipRow, useTip } from './Tooltip'

// Two series (before / after) as paired horizontal bars per category.
// 2px surface gap between the pair, values at the tips, legend + tooltip for identity.

export interface PairDatum {
  key: string
  label: string
  a: number | null
  b: number | null
  na?: string
  nb?: string
}

export default function PairedBars({
  data,
  labels,
  max,
  format = (v: number) => String(v),
}: {
  data: PairDatum[]
  labels: [string, string]
  max?: number
  format?: (v: number) => string
}) {
  const { tip, show, hide } = useTip()
  const top = max ?? Math.max(1e-9, ...data.flatMap((d) => [d.a ?? 0, d.b ?? 0]))
  const colors = ['var(--s1)', 'var(--s2)']
  return (
    <div>
      <div className="mb-3">
        <Legend items={[{ label: labels[0], color: colors[0] }, { label: labels[1], color: colors[1] }]} />
      </div>
      <div className="space-y-3">
        {data.map((d) => {
          const content = (
            <>
              <div className="mb-0.5 font-medium">{d.label}</div>
              <TipRow color={colors[0]} value={d.a == null ? '–' : format(d.a)} label={`${labels[0]}${d.na ? ` (${d.na})` : ''}`} />
              <TipRow color={colors[1]} value={d.b == null ? '–' : format(d.b)} label={`${labels[1]}${d.nb ? ` (${d.nb})` : ''}`} />
            </>
          )
          return (
            <div
              key={d.key}
              tabIndex={0}
              className="group outline-none"
              onPointerMove={(e) => show(e, content)}
              onPointerLeave={hide}
              onFocus={(e) => show({ clientX: e.currentTarget.getBoundingClientRect().left, clientY: e.currentTarget.getBoundingClientRect().bottom }, content)}
              onBlur={hide}
            >
              <div className="mb-0.5 text-xs text-ink-2 group-hover:text-ink">{d.label}</div>
              <div className="flex flex-col gap-[2px]">
                {[d.a, d.b].map((v, i) => (
                  <div key={i} className="relative h-[12px] pr-12">
                    <div className="relative h-full">
                      {v != null && (
                        <div
                          className="absolute inset-y-0 left-0 rounded-r-[4px] group-hover:brightness-110"
                          style={{ width: `${Math.max((v / top) * 100, v ? 0.8 : 0)}%`, background: colors[i] }}
                        />
                      )}
                      <span
                        className="absolute top-1/2 -translate-y-1/2 pl-1.5 text-[11px] leading-none tabular-nums text-ink-2"
                        style={{ left: `${v == null ? 0 : (v / top) * 100}%` }}
                      >
                        {v == null ? '–' : format(v)}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )
        })}
      </div>
      <Tip tip={tip} />
    </div>
  )
}
