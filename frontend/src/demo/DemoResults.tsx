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
    <section aria-labelledby="measured-results" className="border-t-2 border-t-foreground px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="font-heading text-xl font-semibold tracking-tight" id="measured-results">Measured results</h2>
        <p className="text-xs text-muted-foreground">Historical evaluation snapshot from the checked-in reports, not this replay</p>
      </div>
      <dl className="mt-5 grid sm:grid-cols-3 sm:divide-x">
        {figures.map((figure) => (
          <div className="min-w-0 border-t py-4 sm:pr-6 sm:[&:not(:first-child)]:pl-6" key={figure.label}>
            <dt className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{figure.label}</dt>
            <dd className="mt-2 font-mono text-2xl font-semibold tracking-tight text-primary tabular-nums">{figure.value}</dd>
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
