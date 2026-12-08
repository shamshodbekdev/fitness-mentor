import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState, type ReactNode } from 'react'
import { authenticate, setAuthListener } from '@/api/client'
import { qk } from '@/api/hooks'
import { Skeleton } from '@/components/ui/Skeleton'
import { Button } from '@/components/ui/Button'
import { useAppStore } from '@/store/app'

export function AuthGate({ children }: { children: ReactNode }) {
  const qc = useQueryClient()
  const [state, setState] = useState<'loading' | 'ok' | 'error'>('loading')
  const setLang = useAppStore((s) => s.setLang)
  const setTheme = useAppStore((s) => s.setTheme)

  useEffect(() => {
    setAuthListener((a) => {
      qc.setQueryData(qk.me, a.me)
      setLang(a.me.lang)
      setTheme(a.me.theme)
    })
    authenticate()
      .then(() => setState('ok'))
      .catch(() => setState('error'))
  }, [qc, setLang, setTheme])

  if (state === 'loading') {
    return (
      <div className="safe-top mx-auto max-w-xl space-y-4 px-4 pt-6">
        <Skeleton className="h-8 w-2/3" />
        <Skeleton className="h-44" />
        <Skeleton className="h-24" />
        <Skeleton className="h-24" />
      </div>
    )
  }
  if (state === 'error') {
    return (
      <div className="grid min-h-dvh place-items-center px-8 text-center">
        <div>
          <p className="font-display text-title font-bold">Fitness Mentor</p>
          <p className="text-muted mt-2 text-sm">
            Ilovani Telegram orqali oching · Откройте приложение через Telegram
          </p>
          <Button className="mt-6" variant="secondary" onClick={() => window.location.reload()}>
            ↻
          </Button>
        </div>
      </div>
    )
  }
  return <>{children}</>
}
