import { useEffect, useRef } from 'react'
import { ChevronDown, ChevronUp, FileText, X } from 'lucide-react'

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
  citation: RecordedCitation
  citations: readonly RecordedCitation[]
  onClose: () => void
  onStep: (direction: 1 | -1) => void
}

export function DemoEvidence({ citation, citations, onClose, onStep }: Props) {
  const heading = useRef<HTMLHeadingElement>(null)
  const position = citations.findIndex((item) => item.citation_index === citation.citation_index)
  const multiple = citations.length > 1
  useEffect(() => { heading.current?.focus() }, [citation])
  return (
    <aside
      aria-label="Recorded evidence"
      className="min-w-0 rounded-xl border bg-card [overflow-wrap:anywhere] xl:sticky xl:top-6"
      onKeyDown={(event) => handleCitationKeys(event, onStep, onClose)}
    >
      <div className="flex items-center justify-between border-b px-5 py-3">
        <h2 className="flex items-center gap-2 font-medium focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring" ref={heading} tabIndex={-1}>
          <FileText aria-hidden className="size-4 text-brand" /> Evidence{multiple ? <span className="text-xs text-muted-foreground">{position + 1} / {citations.length}</span> : null}
        </h2>
        <div className="flex items-center">
          {multiple ? (
            <>
              <Button aria-keyshortcuts="[" aria-label="Previous citation" disabled={position <= 0} onClick={() => onStep(-1)} size="icon-sm" variant="ghost"><ChevronUp /></Button>
              <Button aria-keyshortcuts="]" aria-label="Next citation" disabled={position >= citations.length - 1} onClick={() => onStep(1)} size="icon-sm" variant="ghost"><ChevronDown /></Button>
            </>
          ) : null}
          <Button aria-keyshortcuts="Escape" aria-label="Close evidence" onClick={onClose} size="icon-sm" variant="ghost"><X /></Button>
        </div>
      </div>
      <div className="space-y-5 p-5">
        <div>
          <p className="font-mono text-xs text-brand">{citation.citation_label}</p>
          <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{citation.location_label}</p>
        </div>
        <div className="rounded-lg border border-brand/30 bg-brand/5 p-4 text-sm">
          <QuoteHighlight chunkText={citation.quoted_text} quotedText={citation.quoted_text} />
        </div>
        <p className="text-xs leading-relaxed text-muted-foreground">
          Exact excerpt saved with this evaluation answer. The live workspace also loads surrounding passages and the original filing link.
        </p>
        <dl className="border-t pt-3 text-xs">
          <dt className="text-muted-foreground">Source chunk</dt>
          <dd className="mt-1 break-all font-mono">{citation.chunk_id}</dd>
        </dl>
      </div>
    </aside>
  )
}
