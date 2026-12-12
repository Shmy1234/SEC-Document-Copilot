import { TooltipProvider } from '@/components/ui/tooltip'
import { DemoWorkspace } from './DemoWorkspace'

export default function DemoApp() {
  return (
    <TooltipProvider>
      <DemoWorkspace />
    </TooltipProvider>
  )
}
