import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'

import { launchDemo } from './demo.mjs'
import { readReports } from './results.mjs'
import { formatMeasured, formatRecordings } from './seed-demo.mjs'

const read = (name) => readFileSync(new URL(name, import.meta.url), 'utf8')

test('reproduces the measured results shown in the replay from the checked-in reports', () => {
  assert.equal(formatMeasured(readReports()), read('../frontend/src/demo/results.json'))
})

test('reproduces the checked-in recording with all four distinct outcomes', () => {
  const { rows } = JSON.parse(read('../backend/evals/results/answer_runs/run1.json'))
  const expected = read('../frontend/src/demo/recordings.json')
  assert.equal(formatRecordings(rows), expected)
  assert.deepEqual(JSON.parse(expected).cases.map(({ id, answer, error, citations }) => [
    id, Boolean(answer), Boolean(error), Boolean(citations?.length),
  ]), [
    ['margin', true, false, true],
    ['risk', true, false, true],
    ['missing', true, false, false],
    ['blocked', false, true, false],
  ])
})

test('rejects missing and ambiguous recordings', () => {
  assert.throws(() => formatRecordings([]), /margin/)
  const rows = [null, { question: 'What changed?', outputs: { answer: 'Up', error: 'Withheld' } }]
  assert.throws(() => formatRecordings(rows), /exactly one outcome/)
})

function launch({ installed, responses }) {
  const calls = []
  const status = launchDemo({
    hasFile: (path) => {
      assert.match(path.pathname, /frontend[/]node_modules[/]vite[/]bin[/]vite[.]js$/)
      return installed
    },
    spawn: (command, args, options) => {
      calls.push([command, args])
      assert.match(options.cwd, /frontend[/\\]$/)
      return responses.shift()
    },
    seed: () => calls.push('seed'),
    log: { log: () => {}, error: (message) => calls.push(message) },
  })
  return { calls, status }
}

test('runs installed Vite directly and asks Vite to open the replay route', () => {
  const { calls, status } = launch({ installed: true, responses: [{ status: 0 }] })
  assert.equal(status, 0)
  assert.deepEqual(calls, [
    'seed',
    [process.execPath, ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5173', '--open', '/demo']],
  ])
})

test('reports install failure without launching a server', () => {
  const { calls, status } = launch({ installed: false, responses: [{ error: new Error('pnpm missing') }] })
  assert.equal(status, 1)
  assert.deepEqual(calls, ['seed', ['pnpm', ['install', '--frozen-lockfile']], 'pnpm missing'])
})

test('propagates Vite failure after installing dependencies', () => {
  const { calls, status } = launch({ installed: false, responses: [{ status: 0 }, { status: 2 }] })
  assert.equal(status, 2)
  assert.equal(calls[2][0], process.execPath)
})
