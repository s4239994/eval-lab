import type { ConfusionM } from '../data'
import { Tip, TipRow, useTip } from './Tooltip'

// 2x2 confusion matrix as a sequential (one-hue) heat grid. Rows = human, columns = judge.

const STEPS = ['var(--seq-0)', 'var(--seq-1)', 'var(--seq-2)', 'var(--seq-3)', 'var(--seq-4)', 'var(--seq-5)']

export default function Confusion({ m }: { m: ConfusionM }) {
  const { tip, show, hide } = useTip()
  const max = Math.max(1, m.tp, m.fn, m.fp, m.tn)
  const cell = (v: number, name: string, desc: string) => {
    const step = v === 0 ? 0 : Math.max(1, Math.round((v / max) * 5))
    const dark = step >= 4
    return (
      <div
        tabIndex={0}
        onPointerMove={(e) => show(e, <><TipRow value={String(v)} label={name} /><div className="text-ink-2">{desc}</div></>)}
        onPointerLeave={hide}
        onFocus={(e) => show({ clientX: e.currentTarget.getBoundingClientRect().left, clientY: e.currentTarget.getBoundingClientRect().bottom }, <TipRow value={String(v)} label={name} />)}
        onBlur={hide}
        className="grid aspect-[1.6] place-items-center rounded-[4px] outline-none hover:brightness-105 focus:ring-2 focus:ring-ink"
        style={{ background: STEPS[step] }}
      >
        <div className="text-center" style={{ color: dark ? '#ffffff' : 'var(--ink)' }}>
          <div className="text-2xl font-semibold tabular-nums">{v}</div>
          <div className="text-[10px] tracking-wider uppercase opacity-80">{name}</div>
        </div>
      </div>
    )
  }
  return (
    <div className="text-xs">
      <div className="grid grid-cols-[auto_1fr_1fr] gap-[2px]">
        <div />
        <div className="pb-1 text-center text-ink-2">judge PASS</div>
        <div className="pb-1 text-center text-ink-2">judge FAIL</div>
        <div className="flex items-center pr-2 text-ink-2">human PASS</div>
        {cell(m.tp, 'true pass', 'Both said PASS')}
        {cell(m.fn, 'false fail', 'Judge failed an answer the human passed')}
        <div className="flex items-center pr-2 text-ink-2">human FAIL</div>
        {cell(m.fp, 'false pass', 'Judge passed an answer the human failed - the dangerous kind')}
        {cell(m.tn, 'true fail', 'Both said FAIL')}
      </div>
      <Tip tip={tip} />
    </div>
  )
}
