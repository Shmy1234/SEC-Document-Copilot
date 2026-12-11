import { readFileSync } from 'node:fs'

const root = new URL('../backend/evals/results/', import.meta.url)
const read = (path) => JSON.parse(readFileSync(new URL(path, root), 'utf8'))
const retrieval = read('retrieval.json')
const runs = [1, 2, 3].map((index) => read(`answer_runs/run${index}.json`).summary.accurate)
const accuracy = runs.reduce((total, run) => total + run.mean, 0) / runs.length
const baseline = retrieval['hybrid+none']
const reranked = retrieval['hybrid+llm']
console.log('| Result | Historical measured value | Evidence |')
console.log('| --- | --- | --- |')
console.log(`| Answer accuracy, LLM judged | ${(accuracy * 100).toFixed(1)}% mean (${runs.map((run) => (run.mean * 100).toFixed(0)).join('%, ')}%); ${runs[0].cases} questions/run | answer_runs/run1-3.json |`)
console.log(`| Retrieval hit@1 | ${(baseline['hit@1'] * 100).toFixed(1)}% baseline / ${(reranked['hit@1'] * 100).toFixed(1)}% reranked; ${reranked.queries} queries | retrieval.json |`)
console.log(`| Retrieval hit@5 | ${(baseline['hit@5'] * 100).toFixed(1)}% baseline / ${(reranked['hit@5'] * 100).toFixed(1)}% reranked | retrieval.json |`)
console.log(`| Retrieval latency, p50 | ${baseline.p50_ms} ms baseline / ${reranked.p50_ms} ms reranked | retrieval.json |`)