import { Gauge } from 'lucide-react'

import results from './results.json'

const { accuracy, retrieval } = results

const figures = [
  {
    label: 'Answer accuracy',
    value: `${accuracy.mean}%`,
    detail: `LLM-judged mean of ${accuracy.runs.length} runs (${accuracy.runs.join('%, ')}%), ${accuracy.questions} questions each. Refusals and withheld answers count as misses.`,
  },
  {
    label: 'Retrieval hit@1',
    value: `${retrieval.hit1[0]}% → ${retrieval.hit1[1]}%`,
    detail: `Hybrid search, then with LLM reranking, over ${retrieval.queries} queries. Hit@5 ${retrieval.hit5[0]}% → ${retrieval.hit5[1]}%.`,
  },
  {
    label: 'Retrieval latency, p50',
    value: `${retrieval.p50_ms[0]} → ${retrieval.p50_ms[1]} ms`,
    detail: 'The cost of reranking, from the same retrieval run.',
  },
]

export function DemoResults() {
  return (
    <section aria-labelledby="measured-results" className="mt-8 rounded-lg border bg-card p-5 sm:px-7 sm:py-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="flex items-center gap-2 text-base font-semibold tracking-tight" id="measured-results">
          <Gauge aria-hidden className="size-4 text-brand" /> Measured results
        </h2>
        <p className="text-xs text-muted-foreground">Historical evaluation snapshot from the checked-in reports, not this replay</p>
      </div>
      <dl className="mt-4 grid gap-5 sm:grid-cols-3">
        {figures.map((figure) => (
          <div className="min-w-0 border-t pt-3" key={figure.label}>
            <dt className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{figure.label}</dt>
            <dd className="mt-1 font-mono text-2xl font-semibold tracking-tight tabular-nums">{figure.value}</dd>
            <dd className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{figure.detail}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-4 text-xs text-muted-foreground">
        Measured. Sources: <code className="font-mono">{results.sources.answers}</code> and <code className="font-mono">{results.sources.retrieval}</code>. Regenerate with <code className="font-mono">node scripts/results.mjs</code>.
      </p>
    </section>
  )
}
