import { useState } from 'react'

import type { ResearchApproval } from '@/components/chat/message-format'
import { describeError, type ErrorDescription } from '@/components/chat/chat-errors'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import { Button } from '@/components/ui/button'

type ApprovalCardProps = {
  failure?: ErrorDescription | null
  retryApproved?: boolean
  approval: ResearchApproval
  onResolve: (approved: boolean) => Promise<void>
}

/**
 * Human-in-the-loop checkpoint: deep research with a large plan waits here
 * until the analyst runs it or takes a quick answer from the evidence already
 * found.
 */
export function ApprovalCard({ approval, onResolve, failure, retryApproved = true }: ApprovalCardProps) {
  const [pending, setPending] = useState<'run' | 'quick' | null>(null)

  const [error, setError] = useState<ErrorDescription | null>(null)
  const [lastDecision, setLastDecision] = useState(retryApproved)

  async function resolve(approved: boolean) {
    setError(null)
    setLastDecision(approved)
    setPending(approved ? 'run' : 'quick')
    try {
      await onResolve(approved)
    } catch (unknownError) {
      setError(describeError(unknownError))
    } finally {
      setPending(null)
    }
  }

  const activeError = error ?? failure

  return (
    <div className="space-y-3 rounded-xl border bg-card p-4" role="group" aria-label="Research plan">
      <div>
        <p className="text-sm font-medium">Approve this research plan?</p>
        <p className="text-sm text-muted-foreground">
          {approval.subQueries.length} searches before the agent writes an answer.
        </p>
      </div>
      <ol className="list-decimal space-y-1 pl-5 text-sm">
        {approval.subQueries.map((query) => (
          <li key={query}>{query}</li>
        ))}
      </ol>
      {activeError ? (
        <ErrorNotice
          description={activeError.description}
          onRetry={activeError.canRetry ? () => void resolve(lastDecision) : undefined}
          title={activeError.title}
          tone={activeError.tone}
        />
      ) : null}
      <div className="flex flex-wrap gap-2">
        <Button disabled={pending !== null} onClick={() => void resolve(true)} size="sm">
          {pending === 'run' ? 'Researching…' : 'Run research'}
        </Button>
        <Button
          disabled={pending !== null}
          onClick={() => void resolve(false)}
          size="sm"
          variant="outline"
        >
          {pending === 'quick' ? 'Answering…' : 'Quick answer instead'}
        </Button>
      </div>
    </div>
  )
}
