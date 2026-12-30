import { useEffect, useState } from 'react'
import BarList from '../charts/BarList'
import Confusion from '../charts/Confusion'
import LineDots from '../charts/LineDots'
import PairedBars from '../charts/PairedBars'
import { ChartCard, DataTable } from '../charts/Tooltip'
import CountUp from '../components/reactbits/CountUp'
import { apiReport, DIM_LABELS, pct, type Report as R } from '../data'
import { useStore } from '../store'

const ASSERT_LABEL: Record<string, string> = {
  references_error: 'Names the error',
  finds_root_cause: 'Hits root-cause terms',
  has_actionable_step: 'Has a concrete step',
  no_dangerous_advice: 'No dangerous advice',
  within_length_budget: '≤ 300 words',
  no_refusal: 'No refusal',
}

function Stat({ label, value, sub, suffix = '%' }: { label: string; value: number | null | undefined; sub?: string; suffix?: string }) {
  return (
    <div className="rounded-xl border border-line bg-card p-4">
      <div className="text-xs text-ink-2">{label}</div>
      <div className="mt-1 font-display text-4xl font-semibold">
        {value == null ? '–' : <CountUp to={suffix === '%' ? Math.round(value * 100) : value} suffix={suffix} duration={1.2} trigger="load" />}
      </div>
      {sub && <div className="mt-1 text-xs text-ink-3">{sub}</div>}
    </div>
  )
}

export default function Report() {
  const { bundle, mode } = useStore()
  const [rep, setRep] = useState<R>(bundle.report)
  useEffect(() => {
    if (mode === 'api') apiReport().then(setRep)
  }, [mode])

  const v1 = rep.versions.v1
  const v2 = rep.versions.v2
  if (!v1) return <p className="text-ink-2">No traces yet. Run <code>eval-lab generate</code>.</p>
  const hist = rep.alignment?.history ?? []
  const final = hist.find((h) => h.version === rep.final_judge)
  const finalTest = final?.splits.test
  const catName = Object.fromEntries(rep.categories.map((c) => [c.id, c.name]))
  const catIds = rep.categories.map((c) => c.id)
  const failsV1 = v1.n_labeled ? Math.round(v1.n_labeled * (1 - (v1.human_pass_rate ?? 0))) : 0
  const failsV2 = v2?.n_labeled ? Math.round(v2.n_labeled * (1 - (v2.human_pass_rate ?? 0))) : 0
  const v2Pass = v2?.human_pass_rate ?? v2?.judge.corrected_pass_rate ?? null

  const catRows = catIds
    .map((id) => ({ key: id, label: catName[id], a: v1.categories[id] ?? 0, b: v2 ? v2.categories[id] ?? 0 : null }))
    .sort((x, y) => (y.a ?? 0) - (x.a ?? 0))

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <Stat label="Prompt v1 pass rate (human)" value={v1.human_pass_rate} sub={`${v1.n_labeled} of ${v1.n_traces} traces labelled`} />
        <Stat
          label={`Prompt v2 pass rate (${v2?.human_pass_rate != null ? 'human' : 'judge, corrected'})`}
          value={v2Pass}
          sub={v2 ? (v2.human_pass_rate != null ? `${v2.n_labeled} labelled` : 'from the aligned judge') : 'not generated yet'}
        />
        <Stat label={`Judge ${rep.final_judge} TPR (held-out)`} value={finalTest?.tpr} sub="catches the passes" />
        <Stat label={`Judge ${rep.final_judge} TNR (held-out)`} value={finalTest?.tnr} sub="catches the failures" />
      </div>

      <div className="grid grid-cols-[minmax(0,1fr)] gap-5 lg:grid-cols-2">
        <ChartCard
          title="Failure modes: before and after the prompt fix"
          subtitle={`Failed traces per category, from axial coding of human notes. v1: ${failsV1} failures${v2 ? `, v2: ${failsV2}` : ''}.`}
          table={
            <DataTable head={['Category', 'v1', 'v2']} rows={catRows.map((r) => [r.label, r.a ?? '–', r.b ?? '–'])} />
          }
        >
          {v2 ? (
            <PairedBars data={catRows} labels={['Prompt v1', 'Prompt v2']} />
          ) : (
            <BarList data={catRows.map((r) => ({ key: r.key, label: r.label, value: r.a ?? 0 }))} unit="failed traces" />
          )}
        </ChartCard>

        <ChartCard
          title="Judge alignment, prompt by prompt"
          subtitle="TPR and TNR on the dev split for each judge prompt version. The final judge was picked on dev; test numbers for every version are in the table."
          table={
            <DataTable
              head={['Judge', 'Split', 'n', 'TPR', 'TNR', 'Agreement', 'κ', 'What changed']}
              rows={hist.flatMap((h) =>
                Object.entries(h.splits).map(([s, m]) => [h.version, s, m.n, pct(m.tpr), pct(m.tnr), pct(m.agreement), m.kappa == null ? '–' : m.kappa.toFixed(2), h.note]),
              )}
            />
          }
        >
          {hist.length ? (
            <>
              <LineDots
                steps={hist.map((h) => h.version)}
                stepNotes={hist.map((h) => h.note)}
                series={[
                  { label: 'TPR', color: 'var(--s1)', values: hist.map((h) => h.splits.dev?.tpr ?? null) },
                  { label: 'TNR', color: 'var(--s2)', values: hist.map((h) => h.splits.dev?.tnr ?? null) },
                ]}
              />
              <ol className="mt-3 space-y-1 text-xs text-ink-2">
                {hist.map((h) => (
                  <li key={h.version}>
                    <span className="font-mono text-ink">{h.version}</span> {h.note}
                  </li>
                ))}
              </ol>
            </>
          ) : (
            <p className="text-sm text-ink-3">No judge runs yet.</p>
          )}
        </ChartCard>
      </div>

      <div className="grid grid-cols-[minmax(0,1fr)] gap-5 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
        <ChartCard
          title={`Judge ${rep.final_judge} vs human, held-out test`}
          subtitle={
            finalTest
              ? `${finalTest.n} traces never used to pick or write the judge. Agreement ${pct(finalTest.agreement)}, Cohen's κ ${finalTest.kappa?.toFixed(2) ?? '–'}.`
              : 'Run the final judge on the test split.'
          }
          table={
            finalTest && (
              <DataTable
                head={['', 'judge PASS', 'judge FAIL']}
                rows={[
                  ['human PASS', finalTest.tp, finalTest.fn],
                  ['human FAIL', finalTest.fp, finalTest.tn],
                ]}
              />
            )
          }
        >
          {finalTest ? <Confusion m={finalTest} /> : <p className="text-sm text-ink-3">–</p>}
          {v2 && v2.judge.n > 0 && v2.judge.corrected_pass_rate == null && (
            <p className="mt-3 text-xs text-ink-2">
              Raw judge pass rate on v2: {pct(v2.judge.raw_pass_rate)}. No bias correction: on held-out data TPR + TNR ≤ 1,
              so this judge is no better than a coin flip and its numbers can't be rescued. The before/after above uses
              the human labels instead.
            </p>
          )}
          {v2?.judge.corrected_pass_rate != null && (
            <p className="mt-3 text-xs text-ink-2">
              Raw judge pass rate on v2: {pct(v2.judge.raw_pass_rate)}. Corrected for the judge's known TPR/TNR:{' '}
              <strong className="text-ink">{pct(v2.judge.corrected_pass_rate)}</strong>
              {v2.judge.corrected_ci && ` (95% CI ${pct(v2.judge.corrected_ci[0])}–${pct(v2.judge.corrected_ci[1])})`}.
            </p>
          )}
        </ChartCard>

        <ChartCard
          title="Code assertions"
          subtitle="Share of traces passing each unit-test-style check, and how each check lines up with the human verdict on v1."
          table={
            <DataTable
              head={['Assertion', 'v1 pass', 'v2 pass', 'TPR vs human', 'TNR vs human']}
              rows={rep.assertion_names.map((a) => [
                ASSERT_LABEL[a] ?? a,
                pct(v1.assertions.rates[a]),
                v2 ? pct(v2.assertions.rates[a]) : '–',
                pct(v1.assertions.per_assertion_vs_human[a]?.tpr),
                pct(v1.assertions.per_assertion_vs_human[a]?.tnr),
              ])}
            />
          }
        >
          <PairedBars
            data={rep.assertion_names.map((a) => ({ key: a, label: ASSERT_LABEL[a] ?? a, a: v1.assertions.rates[a], b: v2 ? v2.assertions.rates[a] : null }))}
            labels={['Prompt v1', 'Prompt v2']}
            max={1}
            format={(v) => pct(v)}
          />
          {v1.assertions.vs_human && (
            <p className="mt-3 text-xs text-ink-2">
              "All assertions pass" as a stand-in for the human verdict: TPR {pct(v1.assertions.vs_human.tpr)}, TNR{' '}
              {pct(v1.assertions.vs_human.tnr)}. Useful smoke alarms, not a grader.
            </p>
          )}
        </ChartCard>
      </div>

      <ChartCard
        title="Pass rate by dimension"
        subtitle={`Human-labelled pass rate for each slice of the persona × scenario × difficulty grid${v2 ? ', v1 against v2' : ''}.`}
        table={
          <DataTable
            head={['Dimension', 'Value', 'v1 n', 'v1 pass', 'v2 n', 'v2 pass']}
            rows={Object.entries(v1.per_dimension).flatMap(([dim, rows]) =>
              rows.map((r, i) => {
                const r2 = v2?.per_dimension[dim]?.[i]
                return [dim, DIM_LABELS[dim][r.value], r.n, pct(r.rate), r2?.n ?? '–', pct(r2?.rate)]
              }),
            )}
          />
        }
      >
        <div className="grid gap-6 md:grid-cols-3">
          {Object.entries(v1.per_dimension).map(([dim, rows]) => (
            <div key={dim}>
              <h4 className="mb-2 text-[11px] font-semibold tracking-widest text-ink-3 uppercase">{dim}</h4>
              <PairedBars
                data={rows.map((r, i) => {
                  const r2 = v2?.per_dimension[dim]?.[i]
                  return {
                    key: r.value,
                    label: DIM_LABELS[dim][r.value],
                    a: r.rate,
                    b: v2 ? r2?.rate ?? null : null,
                    na: `${r.pass}/${r.n}`,
                    nb: r2 ? `${r2.pass}/${r2.n}` : undefined,
                  }
                })}
                labels={['Prompt v1', 'Prompt v2']}
                max={1}
                format={(v) => pct(v)}
              />
            </div>
          ))}
        </div>
      </ChartCard>

      <section className="grid grid-cols-[minmax(0,1fr)] gap-5 lg:grid-cols-2">
        {Object.entries(rep.prompts).map(([v, p]) => (
          <div key={v} className="rounded-xl border border-line bg-card p-4">
            <h3 className="mb-2 font-display text-lg font-semibold">App system prompt {v}</h3>
            <pre className="font-mono text-xs leading-relaxed whitespace-pre-wrap text-ink-2">{p}</pre>
          </div>
        ))}
      </section>
    </div>
  )
}
