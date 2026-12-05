import { useState } from 'react'

import type { ResearchApproval } from '@/components/chat/message-format'
import { Button } from '@/components/ui/button'

type ApprovalCardProps = {
  approval: ResearchApproval
  onResolve: (approved: boolean) => Promise<void>
}

/**
 * Human-in-the-loop checkpoint: deep research with a large plan waits here
 * until the analyst runs it or takes a quick answer from the evidence already
 * found.
 */
export function ApprovalCard({ approval, onResolve }: ApprovalCardProps) {
  const [pending, setPending] = useState<'run' | 'quick' | null>(null)

  async function resolve(approved: boolean) {
    setPending(approved ? 'run' : 'quick')
    try {
      await onResolve(approved)
    } finally {
      setPending(null)
    }
  }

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
      <div className="flex gap-2">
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
