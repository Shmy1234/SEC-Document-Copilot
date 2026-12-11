import { readFileSync, writeFileSync } from 'node:fs'
import { pathToFileURL } from 'node:url'

const root = new URL('../', import.meta.url)
const recording = 'backend/evals/results/answer_runs/run1.json'
const selections = [
  ['margin', 'Financial lookup', 'Apple / FY2024', 1],
  ['risk', 'Risk disclosure', 'Microsoft / FY2024', 34],
  ['missing', 'Missing evidence', 'Outside the corpus', 90],
  ['blocked', 'Grounding failure', 'Answer withheld', 0],
]
export function formatRecordings(rows) {
  const cases = selections.map(([id, label, scope, index]) => {
    const row = rows?.[index]
    const { answer, error } = row?.outputs ?? {}
    if (!row?.question?.trim() || Boolean(answer?.trim()) === Boolean(error?.trim())) {
      throw new Error(`Expected a question and exactly one outcome for ${id}`)
    }
    return { id, label, scope, question: row.question, ...row.outputs }
  })
  return `${JSON.stringify({ recording, cases }, null, 2)}\n`
}

export function seedDemo() {
  const { rows } = JSON.parse(readFileSync(new URL(recording, root), 'utf8'))
  const destination = new URL('frontend/src/demo/recordings.json', root)
  writeFileSync(destination, formatRecordings(rows))
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  seedDemo()
  console.log(`Seeded ${selections.length} recorded scenarios from ${recording}`)
}
