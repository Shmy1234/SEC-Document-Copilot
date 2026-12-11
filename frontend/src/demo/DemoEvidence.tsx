import { useEffect, useRef } from 'react'
import { FileText, X } from 'lucide-react'

import { QuoteHighlight } from '@/components/chat/QuoteHighlight'
import { Button } from '@/components/ui/button'

export type RecordedCitation = {
  chunk_id: string
  citation_index: number
  quoted_text: string
  citation_label: string
  location_label: string
}

export function DemoEvidence({ citation, onClose }: { citation: RecordedCitation; onClose: () => void }) {
  const heading = useRef<HTMLHeadingElement>(null)
  useEffect(() => { heading.current?.focus() }, [citation])
  return (
    <aside aria-label="Recorded evidence" className="min-w-0 rounded-xl border bg-card lg:sticky lg:top-6">
      <div className="flex items-center justify-between border-b px-5 py-3">
        <h2 className="flex items-center gap-2 font-medium outline-none" ref={heading} tabIndex={-1}>
          <FileText aria-hidden className="size-4 text-brand" /> Evidence
        </h2>
        <Button aria-label="Close evidence" onClick={onClose} size="icon-sm" variant="ghost"><X /></Button>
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
