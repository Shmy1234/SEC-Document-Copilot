import { useCallback, useEffect, useRef, useState } from 'react'

export type ReplayPhase = 'ready' | 'playing' | 'paused' | 'done'

const revealDelay = 900
const reducedMotion = '(prefers-reduced-motion: reduce)'

export function useReplayPlayback() {
  const [phase, setPhase] = useState<ReplayPhase>('ready')
  const controls = useRef<HTMLDivElement>(null)
  const elapsed = useRef(0)
  const reset = useCallback(() => setPhase('ready'), [])

  useEffect(() => {
    if (phase !== 'playing') return

    const preference = window.matchMedia(reducedMotion)
    const start = performance.now()
    const finish = () => setPhase('done')
    const pauseWhenHidden = () => {
      if (document.hidden) setPhase('paused')
    }
    const showStaticResult = () => {
      if (preference.matches) finish()
    }
    const observer = new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) setPhase('paused')
    })
    const timer = window.setTimeout(finish, Math.max(0, revealDelay - elapsed.current))

    if (controls.current) observer.observe(controls.current)
    document.addEventListener('visibilitychange', pauseWhenHidden)
    preference.addEventListener('change', showStaticResult)
    pauseWhenHidden()
    showStaticResult()

    return () => {
      elapsed.current += performance.now() - start
      window.clearTimeout(timer)
      observer.disconnect()
      document.removeEventListener('visibilitychange', pauseWhenHidden)
      preference.removeEventListener('change', showStaticResult)
    }
  }, [phase])

  function toggle() {
    if (phase === 'playing') {
      setPhase('paused')
      return
    }
    if (phase !== 'paused') elapsed.current = 0
    setPhase(window.matchMedia(reducedMotion).matches ? 'done' : 'playing')
  }

  return {
    controls,
    phase,
    toggle,
    step: () => setPhase('done'),
    reset,
  }
}
