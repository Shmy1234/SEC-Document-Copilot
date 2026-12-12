import type { UIMessage } from '@ai-sdk/react'
import { BadgeCheck, Check, Copy, SearchX } from 'lucide-react'
import { memo, useRef, useState } from 'react'

import { AnswerBody } from '@/components/chat/AnswerBody'
import { RouteBadge } from '@/components/chat/RouteBadge'
import { CitationChip } from '@/components/chat/CitationChip'
import { messageCitations, messageId, messageRoute, messageText } from '@/components/chat/message-format'
import { Button } from '@/components/ui/button'
import { isGroundedRoute, type Citation } from '@/lib/chat-api'

type AssistantMessageProps = {
  message: UIMessage
  streaming: boolean
  selectedCitationIndex: number | null
  onCitationSelect: (messageId: string, citation: Citation, chip: HTMLButtonElement | null) => void
}

/** Memoised: while one answer streams, settled answers skip re-rendering. */
export const AssistantMessage = memo(function AssistantMessage({
  message,
  streaming,
  selectedCitationIndex,
  onCitationSelect,
}: AssistantMessageProps) {
  const text = messageText(message)
  const citations = messageCitations(message)
  const route = messageRoute(message)
  const chipRefs = useRef(new Map<number, HTMLButtonElement | null>())
  const [copied, setCopied] = useState(false)

  // A finished corpus answer with no citations is the grounding contract refusing
  // to guess. Say so plainly rather than letting it pass as a sourced answer.
  // Instant and direct replies never search the corpus, so the absence of
  // citations says nothing about the evidence — warning there was a false alarm.
  const insufficientEvidence =
    !streaming &&
    text.length > 0 &&
    citations.length === 0 &&
    isGroundedRoute(route)

  async function copyAnswer() {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    globalThis.setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div className="group/message w-full">
      <div className="mb-2 flex items-center gap-2">
        <p className="font-mono text-[0.6875rem] tracking-tight text-muted-foreground">COPILOT</p>
        {route ? <RouteBadge route={route} /> : null}
      </div>

      {insufficientEvidence ? (
        <div className="mb-3 flex items-center gap-2 rounded-md border-l-2 border-info bg-muted px-3 py-2 text-muted-foreground">
          <SearchX aria-hidden className="size-3.5 shrink-0 text-info" />
          <span className="text-sm">No supporting passage found in the corpus, so no claim is cited</span>
        </div>
      ) : null}

      <AnswerBody streaming={streaming} text={text} />

      {citations.length ? (
        <div className="mt-4 border-t pt-3">
          <p className="mb-2 flex items-center gap-1.5 font-mono text-[0.6875rem] tracking-tight text-muted-foreground">
            <BadgeCheck aria-hidden className="size-3.5 text-success" />
            {citations.length} {citations.length === 1 ? 'SOURCE' : 'SOURCES'} · GROUNDING CHECKED
          </p>
          <div className="flex flex-wrap gap-1.5">
            {citations.map((citation) => (
              <CitationChip
                citation={citation}
                key={`${citation.chunk_id}-${citation.citation_index}`}
                onSelect={() =>
                  onCitationSelect(
                    messageId(message),
                    citation,
                    chipRefs.current.get(citation.citation_index) ?? null,
                  )
                }
                ref={(node) => {
                  chipRefs.current.set(citation.citation_index, node)
                }}
                selected={selectedCitationIndex === citation.citation_index}
              />
            ))}
          </div>
        </div>
      ) : null}

      {!streaming && text ? (
        <div className="mt-2 opacity-100 transition-opacity md:opacity-0 md:group-hover/message:opacity-100 md:focus-within:opacity-100">
          <Button
            aria-label={copied ? 'Answer copied' : 'Copy answer'}
            onClick={() => void copyAnswer()}
            size="icon-xs"
            variant="ghost"
          >
            {copied ? <Check /> : <Copy />}
          </Button>
        </div>
      ) : null}
    </div>
  )
})
