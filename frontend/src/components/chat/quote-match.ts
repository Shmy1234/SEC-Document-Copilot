export function findQuote(chunkText: string, quotedText: string): [number, number] | null {
  const needle = quotedText.trim()
  if (!needle) return null

  const direct = chunkText.indexOf(needle)
  if (direct !== -1) return [direct, direct + needle.length]

  const normalizedNeedle = needle.replace(/\s+/g, ' ').toLowerCase()
  let normalized = ''
  const indexMap: number[] = []
  let lastWasSpace = false

  for (let index = 0; index < chunkText.length; index += 1) {
    const isSpace = /\s/.test(chunkText[index])
    if (isSpace) {
      if (lastWasSpace) continue
      normalized += ' '
      lastWasSpace = true
    } else {
      normalized += chunkText[index].toLowerCase()
      lastWasSpace = false
    }
    indexMap.push(index)
  }

  const found = normalized.indexOf(normalizedNeedle)
  if (found === -1) return null
  const end = found + normalizedNeedle.length - 1
  return [indexMap[found], indexMap[Math.min(end, indexMap.length - 1)] + 1]
}
