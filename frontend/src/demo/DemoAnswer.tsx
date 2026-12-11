import { BadgeCheck, Play, RotateCcw } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { ErrorNotice } from '@/components/common/ErrorNotice'
import type { RecordedCitation } from './DemoEvidence'

export type RecordedCase = {
  id: string
  label: string
  scope: string
  question: string
  answer?: string
  error?: string
  citations?: RecordedCitation[]
}

type Props = {
  scenario: RecordedCase
  phase: 'ready' | 'playing' | 'done'
  selected: number | null
  onReplay: () => void
  onSelect: (citation: RecordedCitation, chip: HTMLButtonElement) => void
}

export function DemoAnswer({ scenario, phase, selected, onReplay, onSelect }: Props) {
  return (
    <section aria-label="Recorded conversation" className="min-w-0 rounded-xl border bg-card">
      <div className="border-b p-5 sm:p-7">
        <p className="mb-3 font-mono text-xs text-muted-foreground">YOUR QUESTION</p>
        <h2 className="text-lg leading-relaxed font-medium sm:text-xl">{scenario.question}</h2>
      </div>
      <div aria-busy={phase === 'playing'} aria-live="polite" className="p-5 sm:p-7">
        {phase === 'ready' ? (
          <div className="space-y-5 py-5">
            <p className="max-w-md text-sm leading-relaxed text-muted-foreground">Replay a saved research turn, then select its citation to inspect the evidence.</p>
            <Button onClick={onReplay}><Play aria-hidden />Replay answer</Button>
          </div>
        ) : phase === 'playing' ? (
          <div aria-live="polite" className="space-y-4 py-5" role="status">
            <p className="text-sm text-brand">Replaying recorded answer...</p>
            <div className="h-3 w-5/6 rounded bg-muted motion-safe:animate-pulse" />
            <div className="h-3 w-2/3 rounded bg-muted motion-safe:animate-pulse" />
            <p className="text-xs text-muted-foreground">Playback timing is simulated. No live search or model call.</p>
          </div>
        ) : (
          <div className="space-y-5">
            <p className="font-mono text-xs text-muted-foreground">COPILOT / RECORDED OUTPUT</p>
            {scenario.error ? (
              <ErrorNotice description="The recorded turn failed its grounding check. Its answer was withheld. Choose another scenario to inspect a supported answer." title="Answer withheld by grounding check" tone="withheld" />
            ) : (
              <p className="whitespace-pre-wrap text-base leading-7">{scenario.answer}</p>
            )}
            {scenario.citations?.length ? (
              <div className="space-y-3 border-t pt-4">
                <p className="flex items-center gap-2 text-xs text-muted-foreground"><BadgeCheck aria-hidden className="size-4 text-success" />Citations from the recorded run</p>
                {scenario.citations.map((citation) => (
                  <Button aria-pressed={selected === citation.citation_index} className="h-auto min-h-10 max-w-full whitespace-normal text-left font-mono text-xs" key={citation.citation_index} onClick={(event) => onSelect(citation, event.currentTarget)} variant="outline">
                    [{citation.citation_index + 1}] {citation.citation_label} / Show passage
                  </Button>
                ))}
              </div>
            ) : !scenario.error ? <p className="rounded-md border bg-muted/40 p-3 text-sm text-muted-foreground">No supporting evidence in the corpus. The recorded answer declines to guess.</p> : null}
            <Button onClick={onReplay} size="sm" variant="ghost"><RotateCcw aria-hidden />Replay again</Button>
          </div>
        )}
      </div>
    </section>
  )
}