import { BadgeCheck, ChevronDown, ChevronUp, ExternalLink, TriangleAlert, X } from 'lucide-react'
import { useEffect, useRef, useState, type RefObject } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

import { QuoteHighlight } from '@/components/chat/QuoteHighlight'
import { findQuote } from '@/components/chat/quote-match'
import { handleCitationKeys, stepCitation } from '@/components/chat/citation-nav'
import { describeError, type ErrorDescription } from '@/components/chat/chat-errors'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet'
import { Skeleton } from '@/components/ui/skeleton'
import { chatApi, type CitationChunk, type CitationSource } from '@/lib/chat-api'
import { formatFilingDate } from '@/lib/format'
import { cn } from '@/lib/utils'

export type SelectedCitation = {
  messageId: string
  citationIndex: number
}

type EvidencePanelProps = {
  selection: SelectedCitation
  citationIndexes: readonly number[]
  onNavigate: (citationIndex: number) => void
  onClose: () => void
}

type EvidenceBodyProps = Omit<EvidencePanelProps, 'onNavigate'> & {
  onStep: (step: 1 | -1) => void
  headingRef: RefObject<HTMLHeadingElement | null>
}

function useCitationSource({ messageId, citationIndex }: SelectedCitation) {
  const [source, setSource] = useState<CitationSource | null>(null)
  const [error, setError] = useState<ErrorDescription | null>(null)
  const [reloadToken, setReloadToken] = useState(0)

  // No reset needed here: the body is keyed by selection, so a different citation
  // mounts a fresh component rather than reusing this state.
  useEffect(() => {
    let cancelled = false

    chatApi
      .getCitationSource(messageId, citationIndex)
      .then((value) => {
        if (!cancelled) setSource(value)
      })
      .catch((unknownError: unknown) => {
        if (!cancelled) setError(describeError(unknownError))
      })

    return () => {
      cancelled = true
    }
  }, [messageId, citationIndex, reloadToken])

  return {
    source,
    error,
    reload: () => {
      setError(null)
      setReloadToken((token) => token + 1)
    },
  }
}

function EvidencePanelBody({ selection, citationIndexes, headingRef, onStep, onClose }: EvidenceBodyProps) {
  const { source, error, reload } = useCitationSource(selection)
  const position = citationIndexes.indexOf(selection.citationIndex)

  useEffect(() => {
    headingRef.current?.focus()
  }, [headingRef])

  return (
    <>
      <div className="flex min-h-14 items-center justify-between gap-3 border-b px-4 py-2.5">
        <div className="flex min-w-0 items-baseline gap-2">
          <h2 className="font-medium focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-ring" ref={headingRef} tabIndex={-1}>Evidence</h2>
          {citationIndexes.length > 1 && position !== -1 ? (
            <span className="font-mono text-[0.6875rem] tabular-nums text-muted-foreground">
              {position + 1} / {citationIndexes.length}
            </span>
          ) : null}
        </div>
        <div className="flex items-center gap-0.5">
          {citationIndexes.length > 1 ? (
            <>
              <Button
                aria-keyshortcuts="["
                aria-label="Previous citation"
                disabled={position <= 0}
                onClick={() => onStep(-1)}
                size="icon-sm"
                title="Previous citation ( [ )"
                variant="ghost"
              >
                <ChevronUp />
              </Button>
              <Button
                aria-keyshortcuts="]"
                aria-label="Next citation"
                disabled={position === -1 || position >= citationIndexes.length - 1}
                onClick={() => onStep(1)}
                size="icon-sm"
                title="Next citation ( ] )"
                variant="ghost"
              >
                <ChevronDown />
              </Button>
            </>
          ) : null}
          <Button aria-label="Close evidence" aria-keyshortcuts="Escape" onClick={onClose} size="icon-sm" variant="ghost">
            <X />
          </Button>
        </div>
      </div>

      <div
        className="min-h-0 min-w-0 flex-1 overflow-y-auto px-4 py-4 [overflow-wrap:anywhere] focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring"
        tabIndex={0}
      >
        {error ? (
          <ErrorNotice
            description={error.description}
            onRetry={error.canRetry ? reload : undefined}
            title={error.title}
            tone={error.tone}
          />
        ) : !source ? (
          <div className="space-y-2" aria-label="Loading passage" role="status">
            <Skeleton className="h-3 w-1/3" />
            <Skeleton className="h-16 w-full" />
            <Skeleton className="h-3 w-full" />
            <Skeleton className="h-3 w-full" />
            <Skeleton className="h-3 w-4/5" />
          </div>
        ) : (
          <div className="space-y-5">
            <FilingFacts source={source} />
            <div>
              <div className="mb-1.5 flex items-center justify-between gap-2">
                <p className="font-mono text-[0.6875rem] tracking-tight text-muted-foreground">
                  CITED
                </p>
                <QuoteMatch matched={findQuote(source.chunk_text, source.quoted_text) !== null} />
              </div>
              <blockquote className="border-l-2 border-brand pl-3 font-document text-base leading-relaxed">
                {source.quoted_text}
              </blockquote>
            </div>
            <div>
              <p className="mb-1.5 font-mono text-[0.6875rem] tracking-tight text-muted-foreground">
                IN CONTEXT
              </p>
              <div className="space-y-3">
                {source.previous_chunks.map((chunk) => (
                  <ContextChunk chunk={chunk} key={chunk.chunk_id} label="Before" />
                ))}
                <ContextChunk
                  chunk={{
                    chunk_id: source.chunk_id,
                    chunk_index: source.chunk_index,
                    text: source.chunk_text,
                    page_number: source.page_number,
                    section: source.section,
                    kind: source.kind,
                  }}
                  highlight={source.quoted_text}
                  note={
                    source.kind === 'table'
                      ? [source.table_title, source.table_units].filter(Boolean).join(' · ')
                      : undefined
                  }
                  label="Cited"
                  cited
                />
                {source.next_chunks.map((chunk) => (
                  <ContextChunk chunk={chunk} key={chunk.chunk_id} label="After" />
                ))}
              </div>
            </div>
            {source.source_url ? (
              <Button
                render={<a href={source.source_url} rel="noreferrer" target="_blank" />}
                size="sm"
                variant="outline"
              >
                Open the filing on EDGAR
                <ExternalLink aria-hidden />
                <span className="sr-only">(opens in a new tab)</span>
              </Button>
            ) : null}
          </div>
        )}
      </div>
    </>
  )
}

function FilingFacts({ source }: { source: CitationSource }) {
  const facts: [string, string][] = [
    ['Company', source.company_name],
    ['Filing', source.filing_type],
    ['Filed', formatFilingDate(source.filing_date)],
    ['Location', source.location_label],
    ['Section', source.section ?? 'Not listed'],
    ['Page', source.page_number === null ? 'Not listed' : String(source.page_number)],
  ]
  return (
    <dl className="grid grid-cols-2 gap-x-3 gap-y-2 border-b pb-4">
      {facts.map(([label, value]) => (
        <div className="min-w-0" key={label}>
          <dt className="font-mono text-xs tracking-tight text-muted-foreground uppercase">
            {label}
          </dt>
          <dd className="font-mono text-xs tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  )
}

function QuoteMatch({ matched }: { matched: boolean }) {
  const Icon = matched ? BadgeCheck : TriangleAlert
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 text-[0.6875rem]',
        matched ? 'text-success' : 'text-warning',
      )}
    >
      <Icon aria-hidden className="size-3.5" />
      {matched ? 'Quote found verbatim in the passage' : 'Quote not located verbatim'}
    </span>
  )
}

function ContextChunk({
  chunk,
  label,
  cited = false,
  highlight,
  note,
}: {
  chunk: CitationChunk
  label: string
  cited?: boolean
  highlight?: string
  note?: string
}) {
  return (
    <div className={cn('rounded-md border p-3', cited ? 'border-brand/50 bg-card' : 'bg-background/60')}>
      <p className="mb-2 font-mono text-xs tracking-tight text-muted-foreground">
        {label} · #{chunk.chunk_index}{chunk.page_number === null ? '' : ` · p. ${chunk.page_number}`}
      </p>
      {note ? <p className="mb-2 font-mono text-xs text-muted-foreground">{note}</p> : null}
      {highlight && chunk.kind === 'narrative' ? (
        <QuoteHighlight chunkText={chunk.text} quotedText={highlight} />
      ) : (
      <div className="max-w-none break-words text-sm leading-relaxed [&_table]:block [&_table]:w-full [&_table]:overflow-x-auto [&_table]:text-left [&_th]:border [&_th]:border-border [&_th]:bg-muted [&_th]:px-2 [&_th]:py-1 [&_td]:border [&_td]:border-border [&_td]:px-2 [&_td]:py-1">
        <ReactMarkdown remarkPlugins={[remarkGfm]}>{chunk.text}</ReactMarkdown>
      </div>
      )}
    </div>
  )
}

/**
 * Beside the conversation on wide screens, a bottom sheet on narrow ones. Both
 * render the same body, so the verification experience does not fork by viewport.
 */
export function EvidencePanel({ selection, citationIndexes, onNavigate, onClose }: EvidencePanelProps) {
  const headingRef = useRef<HTMLHeadingElement>(null)
  const [isSheet, setIsSheet] = useState(() => window.matchMedia('(max-width: 1279px)').matches)

  useEffect(() => {
    const query = window.matchMedia('(max-width: 1279px)')
    const update = () => setIsSheet(query.matches)
    query.addEventListener('change', update)
    return () => query.removeEventListener('change', update)
  }, [])
  const key = `${selection.messageId}-${selection.citationIndex}`

  const step = (direction: 1 | -1) => {
    const next = stepCitation(citationIndexes, selection.citationIndex, direction)
    if (next !== null && next !== selection.citationIndex) onNavigate(next)
  }
  if (isSheet) {
    return (
      <Sheet onOpenChange={(open) => !open && onClose()} open>
        <SheetContent className="flex h-dvh flex-col bg-paper p-0 text-paper-foreground md:h-[85svh]" finalFocus={false} initialFocus={headingRef} onKeyDown={(event) => handleCitationKeys(event, step)} showCloseButton={false} side="bottom">
          <SheetTitle className="sr-only">Evidence</SheetTitle>
          <EvidencePanelBody
            citationIndexes={citationIndexes}
            headingRef={headingRef}
            key={key}
            onClose={onClose}
            onStep={step}
            selection={selection}
          />
        </SheetContent>
      </Sheet>
    )
  }

  return (
    <aside aria-label="Evidence" className="flex w-[23rem] shrink-0 flex-col border-l bg-paper text-paper-foreground 2xl:w-[25rem]" onKeyDown={(event) => handleCitationKeys(event, step, onClose)}>
      <EvidencePanelBody
        citationIndexes={citationIndexes}
        headingRef={headingRef}
        key={key}
        onClose={onClose}
        onStep={step}
        selection={selection}
      />
    </aside>
  )
}
