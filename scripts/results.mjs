import { readFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

const root = new URL('../backend/evals/results/', import.meta.url)
const read = (path) => JSON.parse(readFileSync(new URL(path, root), 'utf8'))
const percent = (value, digits = 1) => (value * 100).toFixed(digits)
const validRate = (value) => Number.isFinite(value) && value >= 0 && value <= 1
const validCount = (value) => Number.isSafeInteger(value) && value > 0

export function formatResults(retrieval, reports) {
  const runs = reports.map((report) => report?.summary?.accurate)
  if (!runs.length || runs.some((run) => !validRate(run?.mean) || !validCount(run?.cases))) {
    throw new Error('Answer reports must contain a valid accuracy rate and question count')
  }
  if (runs.some((run) => run.cases !== runs[0].cases)) {
    throw new Error('Answer runs must use the same question count')
  }

  const baseline = retrieval['hybrid+none']
  const reranked = retrieval['hybrid+llm']
  for (const result of [baseline, reranked]) {
    if (!validCount(result?.queries) || !validRate(result['hit@1']) || !validRate(result['hit@5'])
      || result['hit@1'] > result['hit@5'] || !Number.isFinite(result.p50_ms) || result.p50_ms < 0) {
      throw new Error('Retrieval reports must contain valid query counts, hit rates and latency')
    }
  }
  if (baseline.queries !== reranked.queries) {
    throw new Error('Retrieval runs must use the same query count')
  }

  const accuracy = runs.reduce((total, run) => total + run.mean, 0) / runs.length
  return [
    '| Result | Historical measured value | Evidence |',
    '| --- | --- | --- |',
    `| Answer accuracy, LLM judged | ${percent(accuracy)}% mean (${runs.map((run) => percent(run.mean, 0)).join('%, ')}%); ${runs[0].cases} questions/run | answer_runs/run1-3.json |`,
    `| Retrieval hit@1 | ${percent(baseline['hit@1'])}% baseline / ${percent(reranked['hit@1'])}% reranked; ${reranked.queries} queries | retrieval.json |`,
    `| Retrieval hit@5 | ${percent(baseline['hit@5'])}% baseline / ${percent(reranked['hit@5'])}% reranked | retrieval.json |`,
    `| Retrieval latency, p50 | ${baseline.p50_ms} ms baseline / ${reranked.p50_ms} ms reranked | retrieval.json |`,
  ].join('\n')
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const reports = [1, 2, 3].map((index) => read('answer_runs/run' + index + '.json'))
  console.log(formatResults(read('retrieval.json'), reports))
}
