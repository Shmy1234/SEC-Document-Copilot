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
