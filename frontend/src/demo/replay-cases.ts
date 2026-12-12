import type { RecordedCase } from './DemoAnswer'
import recordings from './recordings.json'

const [margin, risk, missing, blocked] = recordings.cases

export const simulatedCases: RecordedCase[] = [
  {
    id: 'instant',
    label: 'Instant',
    scope: 'Greeting / no search',
    simulated: true,
    question: 'Hello! What can I ask here?',
    route: 'instant',
    answer: 'Ask about SEC filings in the corpus. Try a focused financial lookup or a comparison across filings.',
  },
  {
    id: 'direct',
    label: 'Direct',
    scope: 'Product guidance / no search',
    simulated: true,
    question: 'How do I check the evidence behind an answer?',
    route: 'direct',
    answer: 'Select a citation to open its filing passage. The evidence panel shows the saved excerpt, filing section and source chunk. Use the arrow controls to move between citations.',
  },
  {
    id: 'deep',
    label: 'Deep research',
    scope: 'Apple + Microsoft / FY2024',
    simulated: true,
    question: 'Compare Apple product-margin headwinds and Microsoft AI security risks in FY2024.',
    route: 'deep_rag',
    steps: [
      'Search Apple fiscal 2024 filing for product-margin drivers.',
      'Search Microsoft fiscal 2024 filing for internal generative-AI risks.',
      'Synthesize the two filings with a citation for each finding.',
    ],
    answer: 'Apple: cost savings lifted Products gross margin, partly offset by product mix and currency weakness. [1]\n\nMicrosoft: internal generative-AI use may create new attack methods; security controls may not keep pace with emerging threats or regulations. [2]\n\nTogether, these filings illustrate operating headwinds and technology-control risks.',
    citations: [
      ...(margin.citations ?? []),
      ...(risk.citations ?? []).map((citation) => ({ ...citation, citation_index: 1 })),
    ],
  },
]

export const replayCases: RecordedCase[] = [margin, ...simulatedCases, risk, blocked, missing]
