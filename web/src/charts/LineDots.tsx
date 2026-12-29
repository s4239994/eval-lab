import { useRef, useState } from 'react'
import { Legend, Tip, TipRow, useTip } from './Tooltip'

// Iteration history: a few series over discrete steps (judge prompt versions).
// 2px lines, >=8px dots with a 2px surface ring, crosshair snaps to the nearest step.

export interface LineSeries {
  label: string
  color: string
  values: (number | null)[]
}

export default function LineDots({ steps, series, stepNotes }: { steps: string[]; series: LineSeries[]; stepNotes?: string[] }) {
  const W = 520
  const H = 220
  const m = { l: 40, r: 64, t: 12, b: 28 }
  const iw = W - m.l - m.r
  const ih = H - m.t - m.b
  const x = (i: number) => m.l + (steps.length === 1 ? iw / 2 : (i / (steps.length - 1)) * iw)
  const y = (v: number) => m.t + (1 - v) * ih
  const { tip, show, hide } = useTip()
  const [hover, setHover] = useState<number | null>(null)
  const svgRef = useRef<SVGSVGElement>(null)

  const onMove = (e: React.PointerEvent) => {
    const svg = svgRef.current
    if (!svg) return
    const r = svg.getBoundingClientRect()
    const px = ((e.clientX - r.left) / r.width) * W
    let best = 0
    steps.forEach((_, i) => {
      if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i
    })
    setHover(best)
    show(
      e,
      <>
        <div className="mb-0.5 font-medium">{steps[best]}</div>
        {series.map((s) => (
          <TipRow key={s.label} color={s.color} value={s.values[best] == null ? '–' : `${Math.round(s.values[best]! * 100)}%`} label={s.label} />
        ))}
        {stepNotes?.[best] && <div className="mt-1 text-ink-2">{stepNotes[best]}</div>}
      </>,
    )
  }

  return (
    <div>
      <div className="mb-2">
        <Legend items={series.map((s) => ({ label: s.label, color: s.color, shape: 'line' as const }))} />
      </div>
      <svg
        ref={svgRef}
        viewBox={`0 0 ${W} ${H}`}
        className="w-full touch-none"
        role="img"
        aria-label={`Line chart of ${series.map((s) => s.label).join(', ')} across ${steps.join(', ')}`}
        onPointerMove={onMove}
        onPointerLeave={() => {
          setHover(null)
          hide()
        }}
      >
        {[0, 0.25, 0.5, 0.75, 1].map((g) => (
          <g key={g}>
            <line x1={m.l} x2={W - m.r} y1={y(g)} y2={y(g)} stroke={g === 0 ? 'var(--axis)' : 'var(--grid)'} strokeWidth={1} />
            <text x={m.l - 8} y={y(g) + 4} textAnchor="end" fontSize={11} fill="var(--ink-2)" className="tabular-nums">
              {g * 100}%
            </text>
          </g>
        ))}
        {steps.map((s, i) => (
          <text key={s} x={x(i)} y={H - 8} textAnchor="middle" fontSize={11} fill="var(--ink-2)" fontFamily="var(--font-mono)">
            {s}
          </text>
        ))}
        {hover != null && <line x1={x(hover)} x2={x(hover)} y1={m.t} y2={m.t + ih} stroke="var(--line-2)" strokeWidth={1} />}
        {series.map((s) => {
          const pts = s.values.map((v, i) => (v == null ? null : [x(i), y(v)] as const)).filter(Boolean) as (readonly [number, number])[]
          const last = s.values.length - 1
          return (
            <g key={s.label}>
              <polyline points={pts.map((p) => p.join(',')).join(' ')} fill="none" stroke={s.color} strokeWidth={2} strokeLinejoin="round" strokeLinecap="round" />
              {pts.map(([px, py], i) => (
                <circle key={i} cx={px} cy={py} r={hover === i ? 5.5 : 4.5} fill={s.color} stroke="var(--card)" strokeWidth={2} />
              ))}
              {s.values[last] != null && (
                <text x={x(last) + 10} y={y(s.values[last]!) + 4} fontSize={11} fill="var(--ink)" className="tabular-nums">
                  {s.label} {Math.round(s.values[last]! * 100)}%
                </text>
              )}
            </g>
          )
        })}
      </svg>
      <Tip tip={tip} />
    </div>
  )
}
