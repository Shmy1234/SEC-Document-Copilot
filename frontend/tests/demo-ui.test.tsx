import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it } from 'vitest'

import { stepCitation } from '@/components/chat/citation-nav'
import { DemoAnswer } from '@/demo/DemoAnswer'
import { DemoEvidence } from '@/demo/DemoEvidence'
import recordings from '@/demo/recordings.json'

const [margin, risk, missing, blocked] = recordings.cases
const ignore = () => {}

function renderAnswer(scenario: (typeof recordings.cases)[number], phase: 'ready' | 'playing' | 'done') {
  return renderToStaticMarkup(
    <DemoAnswer onReplay={ignore} onSelect={ignore} phase={phase} scenario={scenario} selected={null} />,
  )
}

describe('recorded answer states', () => {
  it.each([margin, risk])('includes a named citation control for $id', (scenario) => {
    const html = renderAnswer(scenario, 'done')
    expect(html).toContain(scenario.answer)
    expect(html).toContain('Show passage')
    expect(html).toContain('aria-pressed="false"')
    expect(html).toContain('Recorded answer ready')
  })

  it('makes the refusal and withheld answer distinct', () => {
    const refusal = renderAnswer(missing, 'done')
    expect(refusal).toContain('No supporting evidence')
    expect(refusal).not.toContain('Show passage')
    expect(refusal).not.toContain('role="alert"')

    const withheld = renderAnswer(blocked, 'done')
    expect(withheld).toContain('role="alert"')
    expect(withheld).toContain('Answer withheld by grounding check')
    expect(withheld).not.toContain('Show passage')
  })

  it('explains the idle state and announces playback while guarding against duplicate requests', () => {
    expect(renderAnswer(margin, 'ready')).toContain('Replay a saved research turn')
    const playing = renderAnswer(margin, 'playing')
    expect(playing).toContain('role="status"')
    expect(playing).toContain('aria-disabled="true"')
    expect(playing).not.toContain('Show passage')
  })
})

it('exposes named evidence shortcuts and keeps the evidence sticky at the desktop breakpoint', () => {
  const first = margin.citations?.[0]
  const second = risk.citations?.[0]
  if (!first || !second) throw new Error('Expected two saved citation fixtures')
  const html = renderToStaticMarkup(
    <DemoEvidence citation={first} citations={[first, { ...second, citation_index: 1 }]} onClose={ignore} onStep={ignore} />,
  )
  expect(html).toContain('xl:sticky')
  expect(html).toContain('aria-label="Recorded evidence"')
  expect(html).toContain('aria-keyshortcuts="["')
  expect(html).toContain('aria-keyshortcuts="]"')
  expect(html).toContain('aria-keyshortcuts="Escape"')
  expect(html).toMatch(/<button[^>]*aria-label="Previous citation"[^>]*disabled/)
})

it('steps citation identifiers in display order and clamps at the endpoints', () => {
  expect(stepCitation([3, 9], 3, -1)).toBe(3)
  expect(stepCitation([3, 9], 3, 1)).toBe(9)
  expect(stepCitation([3, 9], 9, -1)).toBe(3)
  expect(stepCitation([3, 9], 9, 1)).toBe(9)
  expect(stepCitation([], 3, 1)).toBeNull()
})
