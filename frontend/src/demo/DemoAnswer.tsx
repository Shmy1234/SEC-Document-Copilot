import { BadgeCheck, FileText } from 'lucide-react'
import type { Ref } from 'react'

import { Button } from '@/components/ui/button'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import { routeMeta } from '@/components/chat/route-meta'
import { CHAT_ROUTES, type ChatRoute } from '@/lib/chat-api'
import type { RecordedCitation } from './DemoEvidence'
import { DemoTransport } from './DemoTransport'
import type { ReplayPhase } from './use-replay-playback'

export type RecordedCase = {
  id: string
  label: string
  scope: string
  simulated?: boolean
  steps?: string[]
  question: string
  route?: string
  answer?: string
  error?: string
  citations?: RecordedCitation[]
}

type Props = {
  scenario: RecordedCase
  phase: ReplayPhase
  controlsRef?: Ref<HTMLDivElement>
  selected: number | null
  onReplay: () => void
  onReset: () => void
  onStep: () => void
  onSelect: (citation: RecordedCitation, chip: HTMLButtonElement, pointer: boolean) => void
}

export function DemoAnswer({ controlsRef, scenario, phase, selected, onReplay, onReset, onStep, onSelect }: Props) {
  const route = CHAT_ROUTES.includes(scenario.route as ChatRoute) ? routeMeta(scenario.route as ChatRoute) : null
  return (
    <section aria-label="Recorded conversation" className="min-w-0 rounded-lg border bg-card">
      <div className="border-b p-5 sm:px-7 sm:py-6">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{scenario.simulated ? 'simulated replay' : 'Recorded question'}</p>
          <span className="rounded-sm border bg-muted px-2 py-0.5 font-mono text-xs text-muted-foreground">{scenario.scope}</span>
        </div>
        <h2 className="text-xl leading-snug font-semibold tracking-tight sm:text-2xl">{scenario.question}</h2>
      </div>
      <DemoTransport controlsRef={controlsRef} onReplay={onReplay} onReset={onReset} onStep={onStep} phase={phase} />
      <div className="p-5 sm:px-7 sm:py-6">
        <div className={phase === 'playing' || phase === 'paused' ? 'text-base font-medium' : 'sr-only'} role="status">
          {phase === 'playing' ? 'Replaying recorded answer' : phase === 'paused' ? 'Replay paused' : phase === 'done' && !scenario.error ? 'Recorded answer ready' : ''}
        </div>
        {phase === 'ready' ? (
          <p className="max-w-md text-base leading-relaxed text-muted-foreground">Replay a saved research turn or a labeled simulation, then inspect any citations.</p>
        ) : phase !== 'done' ? (
          <p className="mt-2 text-sm text-muted-foreground">Playback timing is simulated. Step to show the recorded result now.</p>
        ) : (
          <div className="space-y-4">
            {route ? (
              <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm">
                <span className="inline-flex items-center gap-1.5 rounded-md border bg-muted px-2 py-0.5 font-medium"><route.icon aria-hidden className="size-3.5 text-brand" />Router path: {route.label}</span>
                <span className="text-muted-foreground">{route.description}</span>
              </p>
            ) : null}
            <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{scenario.simulated ? 'Simulated answer' : 'Recorded answer'}</p>
            {scenario.steps ? (
              <div className="rounded-md border bg-muted/50 p-3 text-sm">
                <p className="font-medium">Research steps: simulated replay</p>
                <ol className="mt-2 list-decimal space-y-1 pl-5 text-muted-foreground">
                  {scenario.steps.map((step) => <li key={step}>{step}</li>)}
                </ol>
              </div>
            ) : null}
            {scenario.error ? (
              <ErrorNotice description="The recorded turn failed its grounding check, so its answer was withheld. The check blocks an answer when a cited quote is not verbatim in the retrieved passage or the quotes do not support its claims and figures. The recording does not name the rule that fired. Choose another scenario to inspect a supported answer." title="Answer withheld by grounding check" tone="withheld" />
            ) : (
              <p className="whitespace-pre-wrap text-base leading-7">{scenario.answer}</p>
            )}
            {scenario.citations?.length ? (
              <div className="space-y-2 border-t pt-4">
                <p className="flex items-center gap-2 text-sm font-medium"><BadgeCheck aria-hidden className="size-4 text-success" />{scenario.simulated ? 'Saved filing excerpts: simulated synthesis' : 'Citations from the recorded run'}</p>
                {scenario.citations.map((citation) => (
                  <Button
                    aria-pressed={selected === citation.citation_index}
                    className="h-auto min-h-11 max-w-full justify-start gap-2 border-input px-3 py-2 text-left whitespace-normal aria-pressed:border-brand aria-pressed:bg-brand-subtle dark:aria-pressed:border-brand dark:aria-pressed:bg-brand-subtle"
                    key={citation.citation_index}
                    onClick={(event) => onSelect(citation, event.currentTarget, event.detail > 0)}
                    variant="outline"
                  >
                    <FileText aria-hidden className="text-brand" />
                    <span><span className="font-mono text-xs">[{citation.citation_index + 1}] {citation.citation_label}</span><span className="mx-2 text-muted-foreground" aria-hidden>·</span>Show passage</span>
                  </Button>
                ))}
              </div>
            ) : !scenario.error && (scenario.route === 'direct' || scenario.route === 'instant') ? <p className="rounded-md border bg-muted px-3 py-2 text-sm text-muted-foreground">No filing search needed. This route answers without retrieval.</p> : !scenario.error ? <p className="rounded-md border-l-2 border-info bg-muted px-3 py-2 text-sm text-muted-foreground">No supporting evidence in the corpus. The recorded answer declines to guess.</p> : null}
          </div>
        )}
      </div>
    </section>
  )
}
