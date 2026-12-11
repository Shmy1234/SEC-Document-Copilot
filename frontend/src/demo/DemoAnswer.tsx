import { BadgeCheck, FileText, Play, RotateCcw } from 'lucide-react'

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
  const status = phase === 'playing' ? 'Replaying recorded answer' : phase === 'done' && !scenario.error ? 'Recorded answer ready' : ''
  return (
    <section aria-label="Recorded conversation" className="min-w-0 rounded-lg border bg-card">
      <div className="border-b p-5 sm:px-7 sm:py-6">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">Question</p>
          <span className="rounded-sm border bg-muted px-2 py-0.5 font-mono text-xs text-muted-foreground">{scenario.scope}</span>
        </div>
        <h2 className="text-xl leading-snug font-semibold tracking-tight sm:text-2xl">{scenario.question}</h2>
      </div>
      <div className="p-5 sm:px-7 sm:py-6">
        <div className="sr-only" role="status">{status}</div>
        {phase === 'ready' ? (
          <p className="max-w-md text-base leading-relaxed text-muted-foreground">Replay a saved research turn, then select its citation to inspect the evidence.</p>
        ) : phase === 'playing' ? (
          <div aria-hidden className="space-y-3">
            <p className="text-base font-medium">{status}…</p>
            <div className="flex h-5 items-center" aria-hidden>
              <span className="size-2 rounded-full bg-brand motion-safe:animate-pulse" />
            </div>
            <p className="text-sm text-muted-foreground">Playback timing is simulated. No live search or model call.</p>
          </div>
        ) : (
          <div className="space-y-4">
            <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">Recorded answer</p>
            {scenario.error ? (
              <ErrorNotice description="The recorded turn failed its grounding check. Its answer was withheld. Choose another scenario to inspect a supported answer." title="Answer withheld by grounding check" tone="withheld" />
            ) : (
              <p className="whitespace-pre-wrap text-base leading-7">{scenario.answer}</p>
            )}
            {scenario.citations?.length ? (
              <div className="space-y-2 border-t pt-4">
                <p className="flex items-center gap-2 text-sm font-medium"><BadgeCheck aria-hidden className="size-4 text-success" />Citations from the recorded run</p>
                {scenario.citations.map((citation) => (
                  <Button
                    aria-pressed={selected === citation.citation_index}
                    className="h-auto min-h-11 max-w-full justify-start gap-2 border-input px-3 py-2 text-left whitespace-normal aria-pressed:border-brand aria-pressed:bg-brand-subtle dark:aria-pressed:border-brand dark:aria-pressed:bg-brand-subtle"
                    key={citation.citation_index}
                    onClick={(event) => onSelect(citation, event.currentTarget)}
                    variant="outline"
                  >
                    <FileText aria-hidden className="text-brand" />
                    <span><span className="font-mono text-xs">[{citation.citation_index + 1}] {citation.citation_label}</span><span className="mx-2 text-muted-foreground" aria-hidden>·</span>Show passage</span>
                  </Button>
                ))}
              </div>
            ) : !scenario.error ? <p className="rounded-md border-l-2 border-info bg-muted px-3 py-2 text-sm text-muted-foreground">No supporting evidence in the corpus. The recorded answer declines to guess.</p> : null}
          </div>
        )}
      </div>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2 border-t px-5 py-4 sm:px-7">
        <Button
          aria-disabled={phase === 'playing'}
          className="min-h-11 px-4"
          onClick={() => { if (phase !== 'playing') onReplay() }}
          variant={phase === 'done' ? 'outline' : 'default'}
        >
          {phase === 'done' ? <RotateCcw aria-hidden /> : <Play aria-hidden />}
          {phase === 'done' ? 'Replay again' : 'Replay answer'}
        </Button>
        <span className="text-sm text-muted-foreground">Simulated playback</span>
      </div>
    </section>
  )
}
