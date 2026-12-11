import { renderToStaticMarkup } from 'react-dom/server'
import { expect, it, vi } from 'vitest'

vi.mock('@/lib/env', () => ({ env: { apiBaseUrl: 'http://localhost' } }))
vi.mock('@/lib/supabase', () => ({ supabase: {} }))

import { RouteBadge } from '../src/components/chat/RouteBadge'
import { RunStatus } from '../src/components/chat/RunStatus'
import { stepCitation } from '../src/components/chat/citation-nav'
import { findQuote } from '../src/components/chat/quote-match'
import { routeMeta } from '../src/components/chat/route-meta'

it('names every answer route in plain words', () => {
  expect(routeMeta('instant').label).toBe('Instant')
  expect(routeMeta('direct').label).toBe('Direct')
  expect(routeMeta('quick_rag').label).toBe('Quick search')
  expect(routeMeta('deep_rag').label).toBe('Deep research')
  expect(routeMeta('quick_rag').grounded).toBe(true)
  expect(routeMeta('instant').grounded).toBe(false)
})

it('renders the route badge with an accessible description', () => {
  const html = renderToStaticMarkup(<RouteBadge route="deep_rag" />)
  expect(html).toContain('Deep research')
  expect(html).toContain('aria-label="Answer path: Deep research')
})

it('steps between citations without running off either end', () => {
  const indexes = [0, 1, 2]
  expect(stepCitation(indexes, 0, 1)).toBe(1)
  expect(stepCitation(indexes, 2, 1)).toBe(2)
  expect(stepCitation(indexes, 0, -1)).toBe(0)
  expect(stepCitation(indexes, 1, -1)).toBe(0)
  expect(stepCitation([], 0, 1)).toBeNull()
})

it('locates a quote across different line wrapping', () => {
  expect(findQuote('Revenue rose\n  sharply in 2024.', 'rose sharply')).toEqual([8, 22])
  expect(findQuote('Revenue rose.', 'fell')).toBeNull()
})

it('shows every run stage with the current one marked and the route once known', () => {
  const html = renderToStaticMarkup(
    <RunStatus route="quick_rag" stages={['routing', 'searching']} />,
  )
  expect(html).toContain('role="status"')
  expect(html).toContain('Searching filings')
  expect(html).toContain('aria-current="step"')
  expect(html).toContain('Quick search')
})
