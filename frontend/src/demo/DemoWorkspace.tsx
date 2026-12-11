import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, Moon, Sun } from 'lucide-react'

import { useTheme } from '@/app/theme-context'
import { stepCitation } from '@/components/chat/citation-nav'
import { Logo } from '@/components/brand/Logo'
import { Button } from '@/components/ui/button'
import { DemoAnswer } from './DemoAnswer'
import { DemoEvidence, type RecordedCitation } from './DemoEvidence'
import recordings from './recordings.json'

function scenarioFromUrl() {
  const id = new URLSearchParams(window.location.search).get('case')
  return recordings.cases.find((item) => item.id === id) ?? recordings.cases[0]
}

export function DemoWorkspace() {
  const { theme, setTheme } = useTheme()
  const [scenario, setScenario] = useState(scenarioFromUrl)
  const [phase, setPhase] = useState<'ready' | 'playing' | 'done'>('ready')
  const [selected, setSelected] = useState<RecordedCitation | null>(null)
  const lastChip = useRef<HTMLButtonElement | null>(null)

  useEffect(() => {
    const navigate = () => { setScenario(scenarioFromUrl()); setPhase('ready'); setSelected(null) }
    window.addEventListener('popstate', navigate)
    return () => window.removeEventListener('popstate', navigate)
  }, [])
  useEffect(() => {
    if (phase !== 'playing') return
    const timer = window.setTimeout(() => setPhase('done'), 900)
    return () => window.clearTimeout(timer)
  }, [phase])

  function closeEvidence() {
    setSelected(null)
    lastChip.current?.focus()
    lastChip.current = null
  }

  function stepEvidence(direction: 1 | -1) {
    if (!selected) return
    const citations: RecordedCitation[] = 'citations' in scenario ? scenario.citations ?? [] : []
    const next = stepCitation(citations.map((item) => item.citation_index), selected.citation_index, direction)
    const citation = citations.find((item) => item.citation_index === next)
    if (citation) setSelected(citation)
  }

  return (
    <div className="min-h-svh bg-background text-foreground">
      <a className="sr-only fixed top-2 left-2 z-50 rounded bg-primary px-4 py-2 text-primary-foreground focus:not-sr-only" href="#demo-main">Skip to demo</a>
      <header className="border-b">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
          <Logo />
          <div className="flex items-center gap-3">
            <span className="rounded border border-brand/30 bg-brand/10 px-2 py-1 font-mono text-[0.6875rem] text-brand">RECORDED DEMO</span>
            <Button aria-label={theme === 'light' ? 'Use dark theme' : 'Use light theme'} onClick={() => setTheme(theme === 'light' ? 'dark' : 'light')} size="icon-sm" variant="ghost">{theme === 'light' ? <Moon /> : <Sun />}</Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-5 py-8 sm:px-8 sm:py-12" id="demo-main" tabIndex={-1}>
        <p className="font-mono text-xs tracking-widest text-brand">SEC FILINGS / EVIDENCE FIRST</p>
        <h1 className="mt-3 max-w-2xl text-3xl leading-tight font-semibold tracking-tight sm:text-4xl">An answer you can trace<br className="hidden sm:block" /> back to the filing.</h1>
        <p className="mt-4 max-w-2xl text-sm leading-6 text-muted-foreground">Explore saved evaluation answers and their source excerpts. No sign-in or API keys. This replay uses recorded outputs; it does not run live research.</p>
        <div className="mt-8 grid items-start gap-6 lg:grid-cols-[13rem_minmax(0,1fr)]">
          <nav aria-label="Demo scenarios" className="grid grid-cols-2 gap-2 lg:grid-cols-1">
            {recordings.cases.map((item) => (
              <a aria-current={item.id === scenario.id ? 'page' : undefined} className={`rounded-lg border p-3 text-sm outline-none transition-colors focus-visible:ring-2 focus-visible:ring-ring ${item.id === scenario.id ? 'border-brand/50 bg-brand/10' : 'border-transparent hover:bg-muted'}`} href={`/demo?case=${item.id}`} key={item.id} onClick={(event) => {
                if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return
                event.preventDefault()
                history.pushState(null, '', `/demo?case=${item.id}`)
                setScenario(item); setPhase('ready'); setSelected(null)
              }}>
                <span className="block font-medium">{item.label}</span>
                <span className="mt-1 block font-mono text-[0.6875rem] text-muted-foreground">{item.scope}</span>
              </a>
            ))}
          </nav>
          <div className={`grid min-w-0 items-start gap-5 ${selected ? 'xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]' : ''}`}>
            <DemoAnswer onReplay={() => { setSelected(null); setPhase('playing') }} onSelect={(citation, chip) => { lastChip.current = chip; setSelected(citation) }} phase={phase} scenario={scenario} selected={selected?.citation_index ?? null} />
            {selected ? <DemoEvidence
              citation={selected}
              citations={'citations' in scenario ? scenario.citations ?? [] : []}
              onClose={closeEvidence}
              onStep={stepEvidence}
            /> : null}
          </div>
        </div>
        <footer className="mt-10 flex flex-wrap items-center justify-between gap-4 border-t pt-5 text-xs text-muted-foreground">
          <p>Source: evaluation run 1. Playback timing is simulated.</p>
          <a className="inline-flex min-h-8 items-center gap-1 underline underline-offset-4 hover:text-foreground" href="https://github.com/Shmy1234/SEC-Document-Copilot">Code, architecture & live setup <ArrowUpRight aria-hidden className="size-3" /></a>
        </footer>
      </main>
    </div>
  )
}