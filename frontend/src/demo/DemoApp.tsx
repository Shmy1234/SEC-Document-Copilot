import { ThemeProvider } from '@/app/ThemeProvider'
import { TooltipProvider } from '@/components/ui/tooltip'
import { DemoWorkspace } from './DemoWorkspace'

export default function DemoApp() {
  return (
    <ThemeProvider>
      <TooltipProvider>
        <DemoWorkspace />
      </TooltipProvider>
    </ThemeProvider>
  )
}
