import { useEffect, useRef } from 'react'

import { findQuote } from '@/components/chat/quote-match'

type QuoteHighlightProps = {
  autoScroll?: boolean
  chunkText: string
  quotedText: string
}

/**
 * The signature moment: the cited quote shown inside its surrounding chunk rather
 * than lifted out of it. Falls back to plain text when the quote cannot be located,
 * because a wrong highlight is worse than none.
 */
export function QuoteHighlight({ autoScroll = true, chunkText, quotedText }: QuoteHighlightProps) {
  const markRef = useRef<HTMLElement>(null)
  const range = findQuote(chunkText, quotedText)

  useEffect(() => {
    if (!autoScroll) return
    markRef.current?.scrollIntoView({
      block: 'nearest',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',
    })
  }, [autoScroll, chunkText, quotedText])

  if (!range) {
    return <p className="font-document text-base leading-[1.65] whitespace-pre-wrap">{chunkText}</p>
  }

  const [start, end] = range
  return (
    <p className="font-document text-base leading-[1.65] whitespace-pre-wrap">
      <span className="text-muted-foreground">{chunkText.slice(0, start)}</span>
      <mark
        className="box-decoration-clone rounded-sm bg-highlight px-0.5 text-paper-foreground"
        ref={markRef}
      >
        {chunkText.slice(start, end)}
      </mark>
      <span className="text-muted-foreground">{chunkText.slice(end)}</span>
    </p>
  )
}
