import type { KeyboardEvent } from 'react'

export function stepCitation(
  indexes: readonly number[],
  current: number,
  step: 1 | -1,
): number | null {
  if (!indexes.length) return null
  const position = indexes.indexOf(current)
  const next = Math.min(Math.max(position + step, 0), indexes.length - 1)
  return indexes[next]
}

export function handleCitationKeys(
  event: KeyboardEvent,
  onStep: (step: 1 | -1) => void,
  onEscape?: () => void,
) {
  if (event.defaultPrevented || event.ctrlKey || event.metaKey || event.altKey) return
  if (event.key === 'Escape' && onEscape) {
    event.preventDefault()
    onEscape()
    return
  }

  const target = event.target
  if (target instanceof Element && target.closest('input, textarea, select, [contenteditable]:not([contenteditable="false"])')) return
  if (event.key === '[' || event.key === ']') {
    event.preventDefault()
    onStep(event.key === '[' ? -1 : 1)
  }
}
