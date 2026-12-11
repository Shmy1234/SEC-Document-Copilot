import { ArrowUpRight, BadgeCheck, Route, TextQuote } from 'lucide-react'

type Example = { company: string; question: string }

const examples: Example[] = [
  {
    company: 'AAPL',
    question: 'How did Apple’s Services revenue mix change between fiscal 2023 and 2024?',
  },
  {
    company: 'NVDA',
    question: 'What risk factors does NVIDIA cite around export controls?',
  },
  {
    company: 'MSFT',
    question: 'What does Microsoft disclose about capital expenditure on AI infrastructure?',
  },
]

const guarantees = [
  { icon: Route, text: 'Each question is routed to the cheapest path that can answer it' },
  { icon: TextQuote, text: 'Every claim carries the passage it came from' },
  { icon: BadgeCheck, text: 'Answers with no supporting passage say so instead of guessing' },
]

type ChatEmptyStateProps = {
  onPick: (question: string) => void
}

export function ChatEmptyState({ onPick }: ChatEmptyStateProps) {
  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-6 py-10">
      <div>
        <h2 className="text-lg font-semibold tracking-tight">Ask about a filing</h2>
        <p className="mt-1 text-muted-foreground">
          10-K filings for Apple, Microsoft, NVIDIA, Alphabet and Amazon, fiscal 2021 to 2025.
        </p>
      </div>

      <ul aria-label="Example questions" className="space-y-1.5">
        {examples.map((example) => (
          <li key={example.question}>
            <button
              className="group flex w-full items-start gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors hover:border-brand/50 hover:bg-muted focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
              onClick={() => onPick(example.question)}
              type="button"
            >
              <span className="mt-0.5 rounded-sm border px-1 font-mono text-[0.6875rem] text-brand">
                {example.company}
              </span>
              <span className="flex-1 text-foreground">{example.question}</span>
              <ArrowUpRight
                aria-hidden
                className="mt-0.5 size-4 shrink-0 text-muted-foreground transition-colors group-hover:text-brand"
              />
            </button>
          </li>
        ))}
      </ul>

      <ul className="space-y-2 border-t pt-4">
        {guarantees.map(({ icon: Icon, text }) => (
          <li className="flex items-center gap-2.5 text-[0.8125rem] text-muted-foreground" key={text}>
            <Icon aria-hidden className="size-4 shrink-0 text-brand" />
            {text}
          </li>
        ))}
      </ul>
    </div>
  )
}
