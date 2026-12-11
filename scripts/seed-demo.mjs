import { readFileSync, writeFileSync } from 'node:fs'

const root = new URL('../', import.meta.url)
const recording = 'backend/evals/results/answer_runs/run1.json'
const { rows } = JSON.parse(readFileSync(new URL(recording, root), 'utf8'))
const selections = [
  ['margin', 'Financial lookup', 'Apple / FY2024', 1],
  ['risk', 'Risk disclosure', 'Microsoft / FY2024', 34],
  ['missing', 'Missing evidence', 'Outside the corpus', 90],
  ['blocked', 'Grounding failure', 'Answer withheld', 0],
]
const cases = selections.map(([id, label, scope, index]) => {
  const { question, outputs } = rows[index]
  if (!question || (!outputs.answer && !outputs.error)) {
    throw new Error(`Incomplete recording for ${id}`)
  }
  return { id, label, scope, question, ...outputs }
})
writeFileSync(
  new URL('frontend/src/demo/recordings.json', root),
  `${JSON.stringify({ recording, cases }, null, 2)}\n`,
)
console.log(`Seeded ${cases.length} recorded scenarios from ${recording}`)
