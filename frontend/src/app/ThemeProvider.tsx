import { useEffect, useMemo, useState, useSyncExternalStore, type ReactNode } from 'react'

import { ThemeContext, type Theme } from '@/app/theme-context'

const STORAGE_KEY = 'theme'

function readStoredTheme(): Theme {
  const stored = localStorage.getItem(STORAGE_KEY)
  return stored === 'light' || stored === 'dark' ? stored : 'system'
}

function systemTheme() {
  return window.matchMedia('(prefers-color-scheme: dark)')
}

function subscribeToSystemTheme(update: () => void) {
  const media = systemTheme()
  media.addEventListener('change', update)
  return () => media.removeEventListener('change', update)
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setThemeState] = useState<Theme>(readStoredTheme)

  const systemDark = useSyncExternalStore(subscribeToSystemTheme, () => systemTheme().matches)
  const resolvedTheme = theme === 'system' ? (systemDark ? 'dark' : 'light') : theme

  useEffect(() => {
    document.documentElement.classList.toggle('dark', resolvedTheme === 'dark')
  }, [resolvedTheme])

  const value = useMemo(
    () => ({
      theme,
      resolvedTheme,
      setTheme: (next: Theme) => {
        localStorage.setItem(STORAGE_KEY, next)
        setThemeState(next)
      },
    }),
    [theme, resolvedTheme],
  )

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}
