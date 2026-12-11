import { useEffect, useRef } from 'react'

import { findQuote } from '@/components/chat/quote-match'

type QuoteHighlightProps = {
  chunkText: string
  quotedText: string
}

/**
 * The signature moment: the cited quote shown inside its surrounding chunk rather
 * than lifted out of it. Falls back to plain text when the quote cannot be located,
 * because a wrong highlight is worse than none.
 */
export function QuoteHighlight({ chunkText, quotedText }: QuoteHighlightProps) {
  const markRef = useRef<HTMLElement>(null)
  const range = findQuote(chunkText, quotedText)

  useEffect(() => {
    markRef.current?.scrollIntoView({
      block: 'nearest',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    })
  }, [chunkText, quotedText])

  if (!range) {
    return <p className="whitespace-pre-wrap leading-relaxed">{chunkText}</p>
  }

  const [start, end] = range
  return (
    <p className="whitespace-pre-wrap leading-relaxed">
      <span className="text-muted-foreground">{chunkText.slice(0, start)}</span>
      <mark
        className="rounded-sm bg-highlight px-0.5 text-foreground ring-1 ring-brand/50"
        ref={markRef}
      >
        {chunkText.slice(start, end)}
      </mark>
      <span className="text-muted-foreground">{chunkText.slice(end)}</span>
    </p>
  )
}
