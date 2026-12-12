import { useEffect, useRef } from 'react'
import { ArrowLeft, ChevronDown, ChevronUp, FileText, X } from 'lucide-react'

import { handleCitationKeys } from '@/components/chat/citation-nav'
import { QuoteHighlight } from '@/components/chat/QuoteHighlight'
import { Button } from '@/components/ui/button'

export type RecordedCitation = {
  chunk_id: string
  citation_index: number
  quoted_text: string
  citation_label: string
  location_label: string
}

type Props = {
  animateEntry?: boolean
  citation: RecordedCitation
  citations: readonly RecordedCitation[]
  onClose: () => void
  onStep: (direction: 1 | -1) => void
}

export function DemoEvidence({ animateEntry, citation, citations, onClose, onStep }: Props) {
  const heading = useRef<HTMLHeadingElement>(null)
  const excerpt = useRef<HTMLQuoteElement>(null)
  const position = citations.findIndex((item) => item.citation_index === citation.citation_index)
  const multiple = citations.length > 1
  useEffect(() => { heading.current?.focus({ preventScroll: true }) }, [citation])
  useEffect(() => {
    const quote = excerpt.current
    const preference = window.matchMedia('(prefers-reduced-motion: reduce)')
    if (!animateEntry || !quote || preference.matches || document.hidden) return

    let animation: Animation | undefined
    let started = false
    const stop = () => animation?.cancel()
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) stop()
      else if (!started && !document.hidden && !preference.matches) {
        started = true
        animation = quote.animate(
          [{ transform: 'translateY(6px)' }, { transform: 'translateY(0)' }],
          { duration: 200, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' },
        )
      }
    })
    const stopWhenHidden = () => { if (document.hidden) stop() }
    const stopForReducedMotion = () => { if (preference.matches) stop() }

    observer.observe(quote)
    document.addEventListener('visibilitychange', stopWhenHidden)
    preference.addEventListener('change', stopForReducedMotion)
    return () => {
      stop()
      observer.disconnect()
      document.removeEventListener('visibilitychange', stopWhenHidden)
      preference.removeEventListener('change', stopForReducedMotion)
    }
  }, [animateEntry, citation])
  return (
    <aside
      aria-label="Recorded evidence"
      className="min-w-0 bg-paper text-paper-foreground [overflow-wrap:anywhere] lg:sticky lg:top-0 lg:max-h-svh lg:overflow-y-auto"
      onKeyDown={(event) => handleCitationKeys(event, onStep, onClose)}
    >
      <div className="sticky top-0 z-10 flex flex-wrap items-center justify-between gap-2 border-t-2 border-b border-t-primary bg-paper px-5 py-2 sm:px-6">
        <h2
          className="flex items-center gap-2 text-xs font-semibold tracking-wide uppercase focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring"
          id="recorded-evidence-heading"
          ref={heading}
          tabIndex={-1}
        >
          <FileText aria-hidden className="size-4 text-primary" /> Source passage
          {multiple ? <span className="font-mono text-xs tabular-nums text-muted-foreground">{position + 1} / {citations.length}</span> : null}
        </h2>
        <div className="flex items-center">
          {multiple ? (
            <>
              <Button aria-keyshortcuts="[" aria-label="Previous citation" className="size-11 lg:size-9" disabled={position <= 0} onClick={() => onStep(-1)} size="icon" variant="ghost"><ChevronUp /></Button>
              <Button aria-keyshortcuts="]" aria-label="Next citation" className="size-11 lg:size-9" disabled={position >= citations.length - 1} onClick={() => onStep(1)} size="icon" variant="ghost"><ChevronDown /></Button>
            </>
          ) : null}
          <Button aria-keyshortcuts="Escape" className="min-h-11 lg:hidden" onClick={onClose} variant="ghost"><ArrowLeft aria-hidden /> Back to answer</Button>
          <Button aria-keyshortcuts="Escape" aria-label="Close evidence" className="hidden size-9 lg:inline-flex" onClick={onClose} size="icon" variant="ghost"><X aria-hidden /></Button>
        </div>
      </div>
      <div className="space-y-6 px-5 py-6 sm:px-6 sm:py-8">
        <div>
          <p className="mb-2 font-mono text-xs font-semibold text-primary">Citation [{citation.citation_index + 1}]</p>
          <h3 className="font-heading text-xl font-semibold tracking-tight">{citation.citation_label}</h3>
          <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{citation.location_label}</p>
        </div>
        <blockquote className="border-l-2 border-primary pl-4 [&_p]:text-[1.0625rem]" ref={excerpt}>
          <QuoteHighlight autoScroll={false} chunkText={citation.quoted_text} quotedText={citation.quoted_text} />
        </blockquote>
        <p className="text-sm leading-relaxed text-muted-foreground">Exact excerpt saved with this evaluation answer. The live workspace also provides surrounding passages and the original filing link.</p>
        <dl className="border-t pt-3 text-xs">
          <dt className="text-muted-foreground">Source chunk</dt>
          <dd className="mt-1 break-all font-mono">{citation.chunk_id}</dd>
        </dl>
      </div>
    </aside>
  )
}
