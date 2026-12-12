import { useEffect, useRef, useState } from 'react'
import { ArrowRight, ArrowUpRight, LibraryBig } from 'lucide-react'

import { stepCitation } from '@/components/chat/citation-nav'
import { Logo } from '@/components/brand/Logo'
import { ThemeToggle } from '@/components/common/ThemeToggle'
import { useIsMobile } from '@/hooks/use-mobile'
import { DemoAnswer } from './DemoAnswer'
import { DemoEvidence, type RecordedCitation } from './DemoEvidence'
import { DemoEvidenceDialog } from './DemoEvidenceDialog'
import { DemoResults } from './DemoResults'
import { useReplayPlayback } from './use-replay-playback'
import { replayCases } from './replay-cases'

function scenarioFromUrl() {
  const id = new URLSearchParams(window.location.search).get('case')
  return replayCases.find((item) => item.id === id) ?? replayCases[0]
}

export function DemoWorkspace() {
  const [scenario, setScenario] = useState(scenarioFromUrl)
  const [selection, setSelection] = useState<{ citation: RecordedCitation; animate: boolean } | null>(null)
  const lastChip = useRef<HTMLButtonElement | null>(null)
  const compact = useIsMobile()
  const { controls, phase, toggle, step, reset } = useReplayPlayback()
  const selected = selection?.citation
  const citations: RecordedCitation[] = 'citations' in scenario ? scenario.citations ?? [] : []

  useEffect(() => {
    const navigate = () => {
      setScenario(scenarioFromUrl())
      reset()
      setSelection(null)
      lastChip.current = null
    }
    window.addEventListener('popstate', navigate)
    return () => window.removeEventListener('popstate', navigate)
  }, [reset])

  function closeEvidence() {
    const chip = lastChip.current
    lastChip.current = null
    setSelection(null)
    requestAnimationFrame(() => chip?.focus())
  }

  function stepEvidence(direction: 1 | -1) {
    if (!selected) return
    const next = stepCitation(citations.map((item) => item.citation_index), selected.citation_index, direction)
    const citation = citations.find((item) => item.citation_index === next)
    if (citation && citation !== selected) setSelection({ citation, animate: false })
  }

  const evidence = selection && (
    <DemoEvidence animateEntry={selection.animate} citation={selection.citation} citations={citations} onClose={closeEvidence} onStep={stepEvidence} />
  )

  return (
    <div className="min-h-svh bg-background text-foreground">
      <a className="sr-only fixed top-2 left-2 z-50 rounded bg-primary px-4 py-2 text-primary-foreground focus:not-sr-only" href="#demo-main">Skip to demo</a>
      <header className="border-b bg-card">
        <div className="mx-auto flex min-h-16 max-w-[90rem] flex-wrap items-center justify-between gap-x-3 px-5 sm:px-8 xl:px-12">
          <a className="inline-flex min-h-11 items-center rounded-sm focus-visible:outline-2 focus-visible:outline-offset-2" href="/"><Logo /></a>
          <div className="flex items-center gap-2 sm:gap-4">
            <span className="inline-flex items-center gap-1.5 rounded-md bg-brand-subtle px-2.5 py-1 text-xs font-medium text-foreground">
              <span aria-hidden className="size-1.5 rounded-full bg-brand" /> Recorded demo
            </span>
            <ThemeToggle />
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[90rem] px-5 pt-8 pb-6 sm:px-8 sm:pt-11 xl:px-12" id="demo-main" tabIndex={-1}>
        <div className="mb-7 border-b pb-6 sm:mb-8 sm:pb-8">
          <h1 className="text-3xl leading-tight font-semibold tracking-[-0.035em] sm:text-5xl">SEC filings replay</h1>
          <p className="mt-3 max-w-2xl text-base leading-relaxed text-muted-foreground">Explore router paths and trace answers to filings. Scripted cases are labeled simulated replay. No account or API keys required.</p>
        </div>
        <div className="grid items-start gap-6 lg:grid-cols-[14rem_minmax(0,1fr)] xl:grid-cols-[15rem_minmax(0,1fr)] xl:gap-8">
          <nav aria-label="Demo scenarios" className="min-w-0 lg:border-r lg:pr-5">
            <p className="mb-3 flex items-center gap-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase"><LibraryBig aria-hidden className="size-4 text-brand" /> Replay library</p>
            <div className="grid grid-cols-2 gap-2 lg:grid-cols-1">
              {replayCases.map((item) => (
                <a
                  aria-current={item.id === scenario.id ? 'page' : undefined}
                  className="group relative flex min-h-15 items-center justify-between gap-1 rounded-md border border-transparent border-l-2 px-3 py-2.5 transition-colors hover:bg-muted focus-visible:outline-2 focus-visible:outline-offset-2 aria-[current=page]:border-l-primary aria-[current=page]:bg-selection"
                  href={'/demo?case=' + item.id}
                  key={item.id}
                  onClick={(event) => {
                    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
                    event.preventDefault()
                    if (item.id === scenario.id) return
                    history.pushState(null, '', '/demo?case=' + item.id)
                    setScenario(item)
                    reset()
                    setSelection(null)
                    lastChip.current = null
                  }}
                >
                  <span>
                    <span className="block text-sm leading-snug font-medium">{item.label}</span>
                    <span className="mt-1 block text-xs leading-snug text-muted-foreground">{item.scope}</span>
                    {item.simulated ? <span className="mt-1 block text-xs font-medium text-brand">simulated replay</span> : null}
                  </span>
                  <ArrowRight aria-hidden className="hidden size-3.5 shrink-0 text-primary group-aria-[current=page]:lg:block" />
                </a>
              ))}
            </div>
          </nav>
          <div className="grid min-w-0 items-start gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(20rem,0.82fr)]">
            <DemoAnswer
              controlsRef={controls}
              onReplay={() => { setSelection(null); toggle() }}
              onReset={() => { setSelection(null); reset() }}
              onSelect={(citation, chip, animate) => { lastChip.current = chip; setSelection({ citation, animate }) }}
              onStep={step}
              phase={phase}
              scenario={scenario}
              selected={selected?.citation_index ?? null}
            />
            {evidence ? compact ? <DemoEvidenceDialog onClose={closeEvidence}>{evidence}</DemoEvidenceDialog> : evidence : (
              <div className="hidden rounded-lg border border-dashed bg-paper/60 px-6 py-7 text-paper-foreground xl:block">
                <p className="text-sm font-semibold">Evidence</p>
                <p className="mt-2 max-w-xs text-sm leading-relaxed text-muted-foreground">
                  {phase === 'done' && !citations.length ? 'This turn has no source passage to display.' : 'Select a citation from a recorded answer to read the filing excerpt here.'}
                </p>
              </div>
            )}
          </div>
        </div>
        <DemoResults />
        <footer className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t pt-4 text-sm text-muted-foreground">
          <p>Sources: evaluation run 1 and labeled simulated replay cases. Playback timing is simulated.</p>
          <a className="inline-flex min-h-9 items-center gap-1.5 rounded-sm underline underline-offset-4 hover:text-primary focus-visible:outline-2 focus-visible:outline-offset-2" href="https://github.com/Shmy1234/SEC-Document-Copilot">Code, architecture & live setup <ArrowUpRight aria-hidden className="size-3.5" /></a>
        </footer>
      </main>
    </div>
  )
}
