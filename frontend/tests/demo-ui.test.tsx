import { renderToStaticMarkup } from 'react-dom/server'
import { describe, expect, it, vi } from 'vitest'

vi.hoisted(() => {
  const local = 'http:' + '/'.repeat(2) + '127.0.0.1:8000'
  vi.stubEnv('VITE_API_BASE_URL', local)
  vi.stubEnv('VITE_SUPABASE_URL', local)
  vi.stubEnv('VITE_SUPABASE_ANON_KEY', 'test-anon-key')
})

import { stepCitation } from '@/components/chat/citation-nav'
import type { RecordedCase } from '@/demo/DemoAnswer'
import { simulatedCases, replayCases } from '@/demo/replay-cases'
import { DemoAnswer } from '@/demo/DemoAnswer'
import { DemoEvidence } from '@/demo/DemoEvidence'
import { DemoResults } from '@/demo/DemoResults'
import recordings from '@/demo/recordings.json'
import results from '@/demo/results.json'

const [margin, risk, missing, blocked] = recordings.cases
const ignore = () => {}

function renderAnswer(scenario: RecordedCase, phase: 'ready' | 'playing' | 'paused' | 'done') {
  return renderToStaticMarkup(
    <DemoAnswer onReplay={ignore} onStep={ignore} onReset={ignore} onSelect={ignore} phase={phase} scenario={scenario} selected={null} />,
  )
}

describe('recorded answer states', () => {
  it.each([margin, risk])('includes a named citation control for $id', (scenario) => {
    const html = renderAnswer(scenario, 'done')
    expect(html).toContain(scenario.answer)
    expect(html).toContain('Show passage')
    expect(html).toContain('aria-pressed="false"')
    expect(html).toContain('Recorded answer ready')
    expect(html).toContain('Router path: Quick search')
  })

  it('shows the measured results from the checked-in reports with their label', () => {
    const html = renderToStaticMarkup(<DemoResults />)
    expect(html).toContain(results.accuracy.mean + '%')
    expect(html).toContain(results.retrieval.hit1[0] + '% → ' + results.retrieval.hit1[1] + '%')
    expect(html).toContain('Historical evaluation snapshot')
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

  it('offers named controls for pausing, stepping and resetting the recording', () => {
    expect(renderAnswer(margin, 'ready')).toContain('Replay a saved research turn')
    const playing = renderAnswer(margin, 'playing')
    expect(playing).toContain('role="status"')
    expect(playing).toContain('Pause replay')
    expect(playing).toContain('Step to result')
    expect(playing).toContain('Reset replay')
    expect(playing).not.toContain('Show passage')
    expect(renderAnswer(margin, 'paused')).toContain('Resume replay')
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

it.each(simulatedCases)('labels $id as simulated in both question and result states', (scenario) => {
  expect(renderAnswer(scenario, 'ready')).toContain('simulated replay')
  const html = renderAnswer(scenario, 'done')
  expect(html).toContain('simulated replay')
  expect(html).toContain('Simulated answer')
  expect(html).not.toContain('No supporting evidence')
  expect(html).not.toContain('Citations from the recorded run')
  if (scenario.route === 'deep_rag') {
    expect(html).toContain('Router path: Deep research')
    expect(html.match(/<li>/g)).toHaveLength(3)
    expect(scenario.citations?.map(({ quoted_text }) => quoted_text)).toEqual([
      margin.citations?.[0].quoted_text, risk.citations?.[0].quoted_text,
    ])
    expect(scenario.citations?.map(({ citation_index }) => citation_index)).toEqual([0, 1])
  } else {
    expect(html).toContain('No filing search needed')
    expect(html).not.toContain('Show passage')
  }
})

it('keeps every evaluated case intact alongside the simulated routes', () => {
  for (const scenario of recordings.cases) {
    expect(replayCases.find(({ id }) => id === scenario.id)).toEqual(scenario)
  }
  expect(new Set(replayCases.map(({ id }) => id)).size).toBe(7)
  expect(new Set(replayCases.map(({ route }) => route)).size).toBe(4)
})
