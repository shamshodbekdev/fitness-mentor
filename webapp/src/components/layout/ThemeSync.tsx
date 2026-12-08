import { useEffect } from 'react'
import { onTelegramThemeChange, setChromeColor, telegramIsDark } from '@/lib/telegram'
import { resolvedTheme, useAppStore } from '@/store/app'

export function ThemeSync() {
  const theme = useAppStore((s) => s.theme)
  const systemDark = useAppStore((s) => s.systemDark)
  const setSystemDark = useAppStore((s) => s.setSystemDark)

  useEffect(() => {
    setSystemDark(telegramIsDark())
    const mq = window.matchMedia?.('(prefers-color-scheme: dark)')
    const onChange = () => setSystemDark(telegramIsDark())
    mq?.addEventListener('change', onChange)
    const offTg = onTelegramThemeChange(onChange)
    return () => {
      mq?.removeEventListener('change', onChange)
      offTg()
    }
  }, [setSystemDark])

  useEffect(() => {
    const mode = resolvedTheme({ theme, systemDark })
    document.documentElement.dataset.theme = mode
    const bg = mode === 'dark' ? '#0b0d10' : '#f3f4f6'
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', bg)
    setChromeColor(bg)
  }, [theme, systemDark])

  useEffect(() => {
    const lang = useAppStore.getState().lang
    document.documentElement.lang = lang
    return useAppStore.subscribe((s) => {
      document.documentElement.lang = s.lang
    })
  }, [])

  return null
}
