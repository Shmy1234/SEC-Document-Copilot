import type { Ref } from 'react'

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
    <section aria-label="Recorded conversation" className="min-w-0 self-stretch bg-card px-4 pt-6 pb-10 sm:px-8 lg:min-h-[calc(100svh-3.5rem)] xl:px-12 xl:pt-9">
      <div className="mx-auto max-w-[42rem]">
        <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs">
          <span className="font-semibold tracking-wide text-primary uppercase">{scenario.simulated ? 'simulated replay' : 'Recorded question'}</span>
          <span className="font-mono text-muted-foreground">{scenario.scope}</span>
        </p>
        <h2 className="mt-3 font-heading text-[1.5rem] leading-[1.25] font-semibold tracking-tight sm:text-[2rem]">{scenario.question}</h2>
        <DemoTransport controlsRef={controlsRef} onReplay={onReplay} onReset={onReset} onStep={onStep} phase={phase} />
        <div className={phase === 'playing' || phase === 'paused' ? 'mt-6 text-base font-medium' : 'sr-only'} role="status">
          {phase === 'playing' ? 'Replaying recorded answer' : phase === 'paused' ? 'Replay paused' : phase === 'done' && !scenario.error ? 'Recorded answer ready' : ''}
        </div>
        {phase === 'ready' ? (
          <p className="mt-6 max-w-md font-document text-lg leading-relaxed text-muted-foreground">Replay a saved research turn or a labeled simulation, then inspect any citations.</p>
        ) : phase !== 'done' ? (
          <p className="mt-2 text-sm text-muted-foreground">Playback timing is simulated. Step to show the recorded result now.</p>
        ) : (
          <div className="mt-6 space-y-6">
            {route ? (
              <p className="flex flex-wrap items-baseline gap-x-2 gap-y-1 text-sm">
                <span className="inline-flex items-center gap-1.5 font-semibold"><route.icon aria-hidden className="size-3.5 self-center text-primary" />Router path: {route.label}</span>
                <span className="text-muted-foreground">{route.description}</span>
              </p>
            ) : null}
            {scenario.steps ? (
              <div className="border-l-2 border-border pl-4 text-sm">
                <p className="font-semibold">Research steps: simulated replay</p>
                <ol className="mt-2 list-decimal space-y-1 pl-5 text-muted-foreground">
                  {scenario.steps.map((step) => <li key={step}>{step}</li>)}
                </ol>
              </div>
            ) : null}
            <div>
              <p className="mb-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase">{scenario.simulated ? 'Simulated answer' : 'Recorded answer'}</p>
              {scenario.error ? (
                <ErrorNotice description="The recorded turn failed its grounding check, so its answer was withheld. The check blocks an answer when a cited quote is not verbatim in the retrieved passage or the quotes do not support its claims and figures. The recording does not name the rule that fired. Choose another scenario to inspect a supported answer." title="Answer withheld by grounding check" tone="withheld" />
              ) : (
                <p className="font-document text-[1.1875rem] leading-[1.7] whitespace-pre-wrap">{scenario.answer}</p>
              )}
            </div>
            {scenario.citations?.length ? (
              <div className="border-t pt-5">
                <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{scenario.simulated ? 'Saved filing excerpts: simulated synthesis' : 'Citations from the recorded run'}</p>
                <ul className="mt-3 flex flex-wrap gap-2">
                  {scenario.citations.map((citation) => (
                    <li className="max-w-full" key={citation.citation_index}>
                      <button
                        aria-pressed={selected === citation.citation_index}
                        className="inline-flex min-h-11 max-w-full items-center gap-2 rounded-sm border border-input bg-background px-3 py-2 text-left text-sm transition-colors duration-150 hover:border-primary hover:bg-selection aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground"
                        onClick={(event) => onSelect(citation, event.currentTarget, event.detail > 0)}
                        type="button"
                      >
                        <span className="font-mono text-xs font-semibold">[{citation.citation_index + 1}]</span>
                        <span className="font-medium">{citation.citation_label}</span>
                        <span aria-hidden>·</span>
                        <span>Show passage</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            ) : !scenario.error && (scenario.route === 'direct' || scenario.route === 'instant') ? (
              <p className="border-l-2 border-border pl-4 text-sm text-muted-foreground">No filing search needed. This route answers without retrieval.</p>
            ) : !scenario.error ? (
              <p className="border-l-2 border-info pl-4 text-sm text-muted-foreground">No supporting evidence in the corpus. The recorded answer declines to guess.</p>
            ) : null}
          </div>
        )}
      </div>
    </section>
  )
}
