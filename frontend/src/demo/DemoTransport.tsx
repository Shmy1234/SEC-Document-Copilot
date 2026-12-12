import { Pause, Play, RotateCcw, StepForward } from 'lucide-react'
import type { Ref } from 'react'

import { Button } from '@/components/ui/button'
import type { ReplayPhase } from './use-replay-playback'

const labels: Record<ReplayPhase, string> = {
  ready: 'Replay answer',
  playing: 'Pause replay',
  paused: 'Resume replay',
  done: 'Replay again',
}

type Props = {
  controlsRef?: Ref<HTMLDivElement>
  onReplay: () => void
  onReset: () => void
  onStep: () => void
  phase: ReplayPhase
}

export function DemoTransport({ controlsRef, onReplay, onReset, onStep, phase }: Props) {
  const Icon = phase === 'playing' ? Pause : Play
  return (
    <div aria-label="Replay controls" className="flex flex-wrap items-center gap-1 border-b px-3 py-3 sm:gap-2 sm:px-7" ref={controlsRef} role="group">
      <Button className="min-h-11 px-3" onClick={onReplay} variant={phase === 'done' ? 'outline' : 'default'}>
        <Icon aria-hidden /> {labels[phase]}
      </Button>
      <Button
        aria-disabled={phase === 'done'}
        aria-label="Step to result"
        className="min-h-11 px-2 aria-disabled:text-muted-foreground"
        onClick={() => { if (phase !== 'done') onStep() }}
        variant="ghost"
      >
        <StepForward aria-hidden /> Step
      </Button>
      <Button
        aria-disabled={phase === 'ready'}
        aria-label="Reset replay"
        className="min-h-11 px-2 aria-disabled:text-muted-foreground"
        onClick={() => { if (phase !== 'ready') onReset() }}
        variant="ghost"
      >
        <RotateCcw aria-hidden /> Reset
      </Button>
    </div>
  )
}
