import { useLayoutEffect, useRef, type ReactNode } from 'react'

type Props = {
  children: ReactNode
  onClose: () => void
}

export function DemoEvidenceDialog({ children, onClose }: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useLayoutEffect(() => {
    const dialog = dialogRef.current
    dialog?.showModal()
    return () => dialog?.close()
  }, [])

  return (
    <dialog
      aria-labelledby="recorded-evidence-heading"
      className="fixed inset-0 m-0 h-dvh max-h-none w-full max-w-none overflow-y-auto overscroll-contain bg-paper text-paper-foreground"
      data-replay-evidence
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
      ref={dialogRef}
    >
      {children}
    </dialog>
  )
}
