import { motion, useReducedMotion } from 'motion/react'
import { useState } from 'react'

import { Logo } from '@/components/brand/Logo'
import { ThemeToggle } from '@/components/common/ThemeToggle'
import { Cite, Eyebrow } from '@/components/home/evidence-parts'
import { StartLink } from '@/components/home/StartLink'
import { buttonVariants } from '@/components/ui/button'
import { cn } from '@/lib/utils'

const QUESTION = 'how did nvidia describe data center demand in 2023 vs 2024?'

/** Each clause ends on the citation that supports it — the point of the demo. */
const CLAUSES = [
  {
    text: 'Management attributed the increase to accelerating demand for its data center platforms',
    cite: 1,
    after: ',',
  },
  {
    text: 'and pointed to supply constraints easing through the year',
    cite: 2,
    after: '.',
  },
]

const SOURCES = [
  {
    n: 1,
    label: '10-K FY2024 · Item 7 · p.31',
    lead: 'Revenue for the segment increased year over year. ',
    quote:
      'The increase reflects accelerating demand for our data center computing platforms across cloud and enterprise customers.',
    tail: ' Gross margin improved over the same period.',
  },
  {
    n: 2,
    label: '10-K FY2024 · Item 7 · p.32',
    lead: 'Shipments were constrained in the prior year. ',
    quote:
      'Supply constraints eased through the period as additional capacity came online with our manufacturing partners.',
    tail: ' We expect capacity to continue expanding.',
  },
]

type Token =
  | { kind: 'word'; order: number; text: string }
  | { kind: 'cite'; order: number; n: number; after: string }

/** Flattened once at module scope: the answer composes word by word, chip last. */
const TOKENS: Token[] = CLAUSES.flatMap((clause, clauseIndex) => {
  const offset = CLAUSES.slice(0, clauseIndex).reduce(
    (total, previous) => total + previous.text.split(' ').length + 1,
    0,
  )
  const words = clause.text.split(' ')

  return [
    ...words.map((text, index) => ({ kind: 'word' as const, order: offset + index, text })),
    { kind: 'cite' as const, order: offset + words.length, n: clause.cite, after: clause.after },
  ]
})

function AnswerText({ activeSource, onSelect }: { activeSource: number; onSelect: (n: number) => void }) {
  const reducedMotion = useReducedMotion()

  return (
    <p className="text-[0.9375rem] leading-relaxed">
      {TOKENS.map((token) =>
        token.kind === 'word' ? (
          <motion.span
            animate={{ opacity: 1, y: 0 }}
            initial={reducedMotion ? false : { opacity: 0, y: '0.3em' }}
            key={token.order}
            transition={{ delay: 0.5 + token.order * 0.02, duration: 0.35 }}
          >
            {token.text}{' '}
          </motion.span>
        ) : (
          <span key={token.order}>
            <motion.button
              animate={{ opacity: 1, scale: 1 }}
              aria-pressed={activeSource === token.n}
              className="cursor-pointer rounded-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
              initial={reducedMotion ? false : { opacity: 0, scale: 0.6 }}
              onClick={() => onSelect(token.n)}
              onFocus={() => onSelect(token.n)}
              onMouseEnter={() => onSelect(token.n)}
              transition={{ delay: 0.65 + token.order * 0.02, duration: 0.3 }}
              type="button"
            >
              <Cite n={token.n} />
              <span className="sr-only">{`Show source ${token.n}`}</span>
            </motion.button>
            {token.after}{' '}
          </span>
        ),
      )}
    </p>
  )
}

function SourceExcerpt({ n }: { n: number }) {
  const reducedMotion = useReducedMotion()
  const source = SOURCES.find((item) => item.n === n) ?? SOURCES[0]

  return (
    <motion.div
      animate={{ opacity: 1, y: 0 }}
      className="mt-5 border-t border-border pt-4"
      initial={reducedMotion ? false : { opacity: 0, y: 6 }}
      key={source.n}
      transition={{ duration: 0.25 }}
    >
      <Eyebrow className="block">{source.label}</Eyebrow>
      <p className="mt-2 font-document text-sm leading-relaxed text-muted-foreground">
        {source.lead}
        <span className="box-decoration-clone rounded-sm bg-highlight px-0.5 text-paper-foreground">{source.quote}</span>
        {source.tail}
      </p>
    </motion.div>
  )
}

export function Hero() {
  const [activeSource, setActiveSource] = useState(1)
  const reducedMotion = useReducedMotion()

  return (
    <header className="mx-auto max-w-7xl px-6 pt-6 pb-16">
      {/* Deliberately not a nav bar: a mark, a way in, and nothing else. */}
      <div className="flex items-center justify-between">
        <Logo />
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <StartLink size="sm" variant="ghost">Sign in</StartLink>
        </div>
      </div>

      {/* Title Case in a monospace face is far wider than lowercase, so the
          headline takes the full column rather than sharing a row with the demo. */}
      <h1 className="mt-12 font-display text-[clamp(1.75rem,6vw,4.75rem)] leading-[1.06] font-semibold tracking-[-0.035em] lg:mt-16">
        {'Specify the filing. '}
        <br />
        Get the passage back.
      </h1>

      <div className="mt-12 grid gap-10 lg:grid-cols-[minmax(0,0.85fr)_minmax(0,1.15fr)] lg:gap-16">
        {/* Stretches to the demo card's height so the two columns share a top
            and bottom edge: copy pinned to the top, actions to the bottom. */}
        <div className="flex flex-col justify-between gap-8">
          <p className="text-lg leading-relaxed text-muted-foreground lg:text-xl">
            Document Copilot answers questions about the 10-K filings of Apple, Microsoft, NVIDIA, Alphabet, and Amazon from fiscal 2021 to 2025. 
            Every answer keeps its evidence attached, so you can check the claim before using it.
            Explore recorded answers without an account, or sign in to research the corpus.
          </p>
          <div className="flex flex-wrap items-center gap-3">
            <a className={cn(buttonVariants({ size: 'lg' }), 'h-11 px-5 text-sm')} href="/demo">Try the recorded demo</a>
            <StartLink className="h-11 px-5 text-sm" size="lg" variant="outline">
              Start asking
            </StartLink>
            <a
              className="inline-flex min-h-11 items-center text-sm font-medium text-muted-foreground underline-offset-4 hover:text-foreground hover:underline focus-visible:outline-2 focus-visible:outline-offset-2"
              href="#how-it-works"
            >
              See how it works ↓
            </a>
          </div>
        </div>

        <motion.div
          animate={{ opacity: 1, y: 0 }}
          className="rounded-lg border border-t-2 border-t-brand bg-paper p-6 text-paper-foreground shadow-sm"
          initial={reducedMotion ? false : { opacity: 0, y: 16 }}
          transition={{ duration: 0.45 }}
        >
          <div className="flex items-baseline justify-between border-b border-border pb-3">
            <Eyebrow>Example</Eyebrow>
            <Eyebrow>Select a citation</Eyebrow>
          </div>
          <p className="mt-4 font-mono text-xs leading-relaxed text-muted-foreground">
            <span className="text-foreground">{'> '}</span>
            {QUESTION}
          </p>
          <div className="mt-4">
            <AnswerText activeSource={activeSource} onSelect={setActiveSource} />
          </div>
          <SourceExcerpt n={activeSource} />
          <p className="mt-4 text-xs text-muted-foreground">
            Illustrative example. Try the recorded demo or sign in to run live queries against the corpus.
          </p>
        </motion.div>
      </div>
    </header>
  )
}
