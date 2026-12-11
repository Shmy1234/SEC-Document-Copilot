// Loaded only on the landing route, so the workspace bundle never pays for the
// display face or the scroll animation runtime.
import '@fontsource-variable/geist-mono/index.css'

import { EvidenceCanvas } from '@/components/home/EvidenceCanvas'
import { Faq } from '@/components/home/Faq'
import { Hero } from '@/components/home/Hero'
import { QuietBand } from '@/components/home/QuietBand'
import { SiteFooter } from '@/components/home/SiteFooter'

export function HomePage() {
  return (
    <div className="min-h-svh bg-background text-foreground">
      <a className="sr-only fixed top-2 left-2 z-50 rounded bg-primary px-4 py-2 text-primary-foreground focus:not-sr-only" href="#home-main">Skip to content</a>
      <main className="min-h-svh bg-background" id="home-main" tabIndex={-1}>
        <Hero />
        <EvidenceCanvas />
        <QuietBand />
        <Faq />
        <SiteFooter />
      </main>
    </div>
  )
}
