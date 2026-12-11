import { Check } from 'lucide-react'
import { useEffect, useState } from 'react'

import { RouteBadge } from '@/components/chat/RouteBadge'
import type { ChatRoute, RunStage } from '@/lib/chat-api'
import { cn } from '@/lib/utils'

type RunStatusProps = {
  stages: readonly RunStage[]
  route: ChatRoute | null
}

/** Copy lives here, not on the wire: the backend sends identifiers only. */
const labels: Record<RunStage, string> = {
  routing: 'Choosing the fastest answer path',
  searching: 'Searching filings',
  analyzing: 'Reading the evidence',
  validating: 'Checking every citation',
  saving: 'Saving the answer',
}

function useElapsedSeconds() {
  const [startedAt] = useState(() => Date.now())
  const [now, setNow] = useState(startedAt)
  useEffect(() => {
    const timer = globalThis.setInterval(() => setNow(Date.now()), 1000)
    return () => globalThis.clearInterval(timer)
  }, [])
  return Math.max(0, Math.floor((now - startedAt) / 1000))
}

export function RunStatus({ stages, route }: RunStatusProps) {
  const current = stages.length - 1
  const elapsed = useElapsedSeconds()

  return (
    <div
      aria-live="polite"
      className="rounded-lg border bg-card/60 px-3 py-2.5"
      role="status"
    >
      <div className="mb-2 flex items-center gap-2">
        <span aria-hidden className="relative flex size-2">
          <span className="absolute inline-flex size-full rounded-full bg-brand/60 motion-safe:animate-ping" />
          <span className="relative inline-flex size-2 rounded-full bg-brand" />
        </span>
        <span className="font-mono text-[0.6875rem] tracking-tight text-muted-foreground">
          WORKING
        </span>
        {route ? <RouteBadge route={route} /> : null}
        <span aria-hidden className="ml-auto font-mono text-[0.6875rem] tabular-nums text-muted-foreground">
          {elapsed}s
        </span>
      </div>
      <ol className="space-y-1">
        {stages.map((item, index) => {
          const done = index < current
          const active = index === current
          return (
            <li
              aria-current={active ? 'step' : undefined}
              className={cn(
                'flex items-center gap-2 text-[0.8125rem]',
                active ? 'text-foreground' : 'text-muted-foreground',
              )}
              key={item}
            >
              {done ? (
                <Check aria-hidden className="size-3.5 text-success" />
              ) : (
                <span aria-hidden className="flex size-3.5 items-center justify-center">
                  <span className="size-1.5 rounded-full bg-brand motion-safe:animate-pulse" />
                </span>
              )}
              {labels[item]}
              {done ? <span className="sr-only">(done)</span> : null}
            </li>
          )
        })}
        {stages.length === 0 ? (
          <li className="text-[0.8125rem] text-muted-foreground">Starting…</li>
        ) : null}
      </ol>
    </div>
  )
}
