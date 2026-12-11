import assert from 'node:assert/strict'
import { execFileSync } from 'node:child_process'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { fileURLToPath } from 'node:url'

import { formatResults } from './results.mjs'

const fixture = new URL('../backend/evals/results/', import.meta.url)
const read = (path) => JSON.parse(readFileSync(new URL(path, fixture), 'utf8'))
const reports = [1, 2, 3].map((index) => read('answer_runs/run' + index + '.json'))

test('CLI output matches the checked-in evidence and README byte for byte', () => {
  const table = formatResults(read('retrieval.json'), reports)
  const readme = readFileSync(new URL('../README.md', import.meta.url), 'utf8').replaceAll('\r\n', '\n')
  const start = readme.indexOf('| Result | Historical measured value | Evidence |')
  assert.ok(start >= 0)
  assert.equal(readme.slice(start).split('\n\n')[0], table)
  const script = fileURLToPath(new URL('./results.mjs', import.meta.url))
  assert.equal(execFileSync(process.execPath, [script], { encoding: 'utf8' }).trimEnd(), table)
})

test('rejects missing, nonfinite and mixed-size answer reports', () => {
  const retrieval = read('retrieval.json')
  assert.throws(() => formatResults(retrieval, []), /valid accuracy/)
  assert.throws(() => formatResults(retrieval, [{ summary: { accurate: { cases: 1, mean: NaN } } }]), /valid accuracy/)
  assert.throws(() => formatResults(retrieval, [reports[0], { summary: { accurate: { cases: 1, mean: 0 } } }]), /same question count/)
})

test('rejects incomparable retrieval runs and inverted hit rates', () => {
  const retrieval = read('retrieval.json')
  retrieval['hybrid+none'].queries++
  assert.throws(() => formatResults(retrieval, reports), /same query count/)
  retrieval['hybrid+none']['hit@1'] = 1
  assert.throws(() => formatResults(retrieval, reports), /valid query counts/)
})
