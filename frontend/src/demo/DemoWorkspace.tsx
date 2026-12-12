import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { ArrowUpRight } from 'lucide-react'

import { stepCitation } from '@/components/chat/citation-nav'
import { Logo } from '@/components/brand/Logo'
import { DemoAnswer } from './DemoAnswer'
import { DemoEvidence, type RecordedCitation } from './DemoEvidence'
import { DemoEvidenceDialog } from './DemoEvidenceDialog'
import { DemoResults } from './DemoResults'
import { useReplayPlayback } from './use-replay-playback'
import { replayCases } from './replay-cases'

const sheetQuery = '(max-width: 1023px)'

function subscribeSheet(onChange: () => void) {
  const query = window.matchMedia(sheetQuery)
  query.addEventListener('change', onChange)
  return () => query.removeEventListener('change', onChange)
}

function useSourceSheet() {
  return useSyncExternalStore(subscribeSheet, () => window.matchMedia(sheetQuery).matches, () => false)
}

function scenarioFromUrl() {
  const id = new URLSearchParams(window.location.search).get('case')
  return replayCases.find((item) => item.id === id) ?? replayCases[0]
}

export function DemoWorkspace() {
  const [scenario, setScenario] = useState(scenarioFromUrl)
  const [selection, setSelection] = useState<{ citation: RecordedCitation; animate: boolean } | null>(null)
  const lastChip = useRef<HTMLButtonElement | null>(null)
  const compact = useSourceSheet()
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
      <header className="border-b bg-background">
        <div className="mx-auto flex min-h-14 max-w-[96rem] items-center justify-between gap-3 px-4 sm:px-6">
          <a className="inline-flex min-h-11 items-center rounded-sm" href="/"><Logo /></a>
          <div className="flex items-center gap-4">
            <span className="rounded-sm border border-primary/45 px-2 py-1 text-xs font-semibold tracking-wide text-primary uppercase">Recorded replay</span>
            <a className="hidden min-h-11 items-center gap-1 rounded-sm text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline md:inline-flex" href="https://github.com/Shmy1234/SEC-Document-Copilot">
              Live setup and code <ArrowUpRight aria-hidden className="size-3.5" />
            </a>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[96rem]" id="demo-main" tabIndex={-1}>
        <div className="grid items-start lg:grid-cols-[minmax(0,1fr)_minmax(21rem,25rem)] xl:grid-cols-[15.5rem_minmax(0,1fr)_minmax(23rem,27rem)]">
          <div className="min-w-0 self-stretch border-b lg:col-span-2 xl:col-span-1 xl:border-r xl:border-b-0">
            <div className="px-4 pt-5 pb-4 sm:px-6 xl:sticky xl:top-0 xl:max-h-svh xl:overflow-y-auto xl:pt-8 xl:pb-8">
            <h1 className="font-heading text-xl leading-tight sm:text-2xl font-semibold tracking-tight">Filings replay</h1>
            <p className="mt-1.5 max-w-xl text-sm leading-relaxed text-muted-foreground">Saved evaluation turns and labeled simulations. No account or API keys.</p>
            <nav aria-label="Demo scenarios" className="mt-4 xl:mt-6">
              <p className="mb-2 text-xs font-semibold tracking-wide text-muted-foreground uppercase">Replay history</p>
              <ol className="-mx-4 flex snap-x scroll-px-4 gap-2 overflow-x-auto px-4 pb-1 sm:-mx-6 sm:scroll-px-6 sm:px-6 xl:mx-0 xl:flex-col xl:gap-0 xl:overflow-visible xl:px-0">
                {replayCases.map((item) => (
                  <li className="shrink-0 snap-start xl:shrink" key={item.id}>
                    <a
                      aria-current={item.id === scenario.id ? 'page' : undefined}
                      className="flex min-h-14 w-44 flex-col justify-center rounded-sm border px-3 py-2 transition-colors duration-150 hover:bg-muted aria-[current=page]:border-primary aria-[current=page]:bg-card xl:w-auto xl:rounded-none xl:border-0 xl:border-l-2 xl:border-transparent xl:py-2.5 xl:aria-[current=page]:border-primary"
                      href={'/demo?case=' + item.id}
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
                      <span className="text-sm leading-snug font-medium">{item.label}</span>
                      <span className="mt-0.5 text-xs leading-snug text-muted-foreground">
                        {item.scope}
                        {item.simulated ? <span className="text-primary"> · simulated</span> : null}
                      </span>
                    </a>
                  </li>
                ))}
              </ol>
            </nav>
            </div>
          </div>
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
          <div className="hidden min-w-0 self-stretch border-l bg-paper lg:block">
            {evidence && !compact ? evidence : (
              <div className="sticky top-0 px-6 py-8 text-paper-foreground">
                <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">Source passage</p>
                <p className="mt-3 max-w-xs font-document text-base leading-relaxed text-muted-foreground">
                  {phase === 'done' && !citations.length ? 'This turn cites no filing passage.' : 'Select a citation in the answer to read the filing passage here.'}
                </p>
              </div>
            )}
          </div>
        </div>
        {evidence && compact ? <DemoEvidenceDialog onClose={closeEvidence}>{evidence}</DemoEvidenceDialog> : null}
        <DemoResults />
        <footer className="flex flex-wrap items-center justify-between gap-3 border-t px-4 py-5 text-sm text-muted-foreground sm:px-6">
          <p>Sources: evaluation run 1 and labeled simulated replay cases. Playback timing is simulated.</p>
          <a className="inline-flex min-h-11 items-center gap-1.5 rounded-sm underline underline-offset-4 hover:text-primary" href="https://github.com/Shmy1234/SEC-Document-Copilot">Code, architecture and live setup <ArrowUpRight aria-hidden className="size-3.5" /></a>
        </footer>
      </main>
    </div>
  )
}
