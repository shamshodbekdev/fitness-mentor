import { useEffect, useRef } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { back, main } from '@/lib/telegram'

const ROOTS = new Set(['/', '/profile'])

/** Keep the native Telegram BackButton in sync with the router. */
export function useBackButtonSync(): void {
  const location = useLocation()
  const navigate = useNavigate()
  useEffect(() => {
    if (ROOTS.has(location.pathname)) {
      back.hide()
      return
    }
    back.show()
    return back.onClick(() => {
      const idx = (window.history.state as { idx?: number } | null)?.idx ?? 0
      if (idx > 0) navigate(-1)
      else navigate('/', { replace: true })
    })
  }, [location.pathname, navigate])
}

/** Bind the native MainButton for a screen's primary CTA. Returns whether it is native. */
export function useMainButton(opts: {
  text: string
  visible: boolean
  enabled?: boolean
  loading?: boolean
  onClick: () => void
}): boolean {
  const handler = useRef(opts.onClick)
  useEffect(() => {
    handler.current = opts.onClick
  })
  const native = main.available()
  useEffect(() => {
    if (!native) return
    main.set({
      text: opts.text,
      visible: opts.visible,
      enabled: opts.enabled,
      loading: opts.loading,
    })
  }, [native, opts.text, opts.visible, opts.enabled, opts.loading])
  useEffect(() => {
    if (!native) return
    const off = main.onClick(() => handler.current())
    return () => {
      off()
      main.set({ text: opts.text, visible: false })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [native])
  return native
}
