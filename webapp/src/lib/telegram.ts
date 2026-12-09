/**
 * Thin, defensive wrapper over @telegram-apps/sdk-react. Every call is guarded so the app
 * also runs in a normal browser (local development, screenshots) without throwing.
 */
import {
  backButton,
  cloudStorage,
  hapticFeedback,
  init,
  isTMA,
  mainButton,
  miniApp,
  openTelegramLink,
  retrieveRawInitData,
  swipeBehavior,
  themeParams,
  viewport,
} from '@telegram-apps/sdk-react'

let ready = false

function safe<T>(fn: () => T): T | undefined {
  try {
    return fn()
  } catch {
    return undefined
  }
}

export function inTelegram(): boolean {
  return safe(() => isTMA()) ?? false
}

export async function initTelegram(): Promise<void> {
  if (ready || !inTelegram()) return
  ready = true
  safe(() => init())
  safe(() => backButton.mount.ifAvailable())
  safe(() => mainButton.mount.ifAvailable())
  safe(() => miniApp.mountSync.ifAvailable())
  safe(() => themeParams.mountSync.ifAvailable())
  safe(() => swipeBehavior.mount.ifAvailable())
  safe(() => swipeBehavior.disableVertical.ifAvailable())
  try {
    if (viewport.mount.isAvailable()) {
      // Never block startup on a client that does not answer the viewport request.
      await Promise.race([viewport.mount(), new Promise((r) => setTimeout(r, 1500))])
      safe(() => viewport.bindCssVars.ifAvailable())
      safe(() => viewport.expand.ifAvailable())
    }
  } catch {
    /* viewport is optional */
  }
  safe(() => miniApp.ready.ifAvailable())
}

declare global {
  interface Window {
    Telegram?: {
      WebApp?: {
        initData?: string
        colorScheme?: 'light' | 'dark'
        onEvent?: (event: string, cb: () => void) => void
        offEvent?: (event: string, cb: () => void) => void
      }
    }
  }
}

function fromLaunchParams(): string | undefined {
  const params = new URLSearchParams(window.location.hash.slice(1) || window.location.search)
  return params.get('tgWebAppData') ?? undefined
}

/** Raw initData: SDK → official WebApp script → launch params → dev override. */
export function initData(): string {
  return (
    safe(() => retrieveRawInitData()) ||
    window.Telegram?.WebApp?.initData ||
    fromLaunchParams() ||
    import.meta.env.VITE_DEV_INIT_DATA ||
    ''
  )
}

/** Telegram's colour scheme → SDK theme params (only when mounted) → OS preference. */
export function telegramIsDark(): boolean {
  const scheme = window.Telegram?.WebApp?.colorScheme
  if (scheme) return scheme === 'dark'
  if (safe(() => themeParams.isMounted())) {
    const fromSdk = safe(() => themeParams.isDark())
    if (typeof fromSdk === 'boolean') return fromSdk
  }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ?? true
}

export function onTelegramThemeChange(cb: () => void): () => void {
  const wa = window.Telegram?.WebApp
  wa?.onEvent?.('themeChanged', cb)
  return () => wa?.offEvent?.('themeChanged', cb)
}

export function setChromeColor(hex: `#${string}`): void {
  safe(() => miniApp.setHeaderColor.ifAvailable(hex))
  safe(() => miniApp.setBackgroundColor.ifAvailable(hex))
  safe(() => miniApp.setBottomBarColor.ifAvailable(hex))
}

export const haptic = {
  tap: () => safe(() => hapticFeedback.impactOccurred.ifAvailable('light')),
  select: () => safe(() => hapticFeedback.selectionChanged.ifAvailable()),
  success: () => safe(() => hapticFeedback.notificationOccurred.ifAvailable('success')),
  warn: () => safe(() => hapticFeedback.notificationOccurred.ifAvailable('warning')),
}

export const back = {
  show: () => safe(() => backButton.show.ifAvailable()),
  hide: () => safe(() => backButton.hide.ifAvailable()),
  onClick: (fn: () => void): (() => void) =>
    safe(() => backButton.onClick.ifAvailable(fn)?.[1]) ?? (() => undefined),
}

export const main = {
  set(params: { text: string; visible: boolean; enabled?: boolean; loading?: boolean }) {
    safe(() =>
      mainButton.setParams.ifAvailable({
        text: params.text,
        isVisible: params.visible,
        isEnabled: params.enabled ?? true,
        isLoaderVisible: params.loading ?? false,
        backgroundColor: '#c6ff3d',
        textColor: '#0b0d10',
      }),
    )
  },
  onClick: (fn: () => void): (() => void) =>
    safe(() => mainButton.onClick.ifAvailable(fn)?.[1]) ?? (() => undefined),
  available: () => inTelegram() && (safe(() => mainButton.setParams.isAvailable()) ?? false),
}

export function openBotLink(url: string): void {
  if (safe(() => openTelegramLink.isAvailable())) {
    safe(() => openTelegramLink(url))
    return
  }
  window.open(url, '_blank', 'noopener')
}

export async function cloudGet(key: string): Promise<string | null> {
  try {
    if (cloudStorage.getItem.isAvailable()) return (await cloudStorage.getItem(key)) || null
  } catch {
    /* fall through */
  }
  return localStorage.getItem(`fm:${key}`)
}

export async function cloudSet(key: string, value: string): Promise<void> {
  localStorage.setItem(`fm:${key}`, value)
  try {
    if (cloudStorage.setItem.isAvailable()) await cloudStorage.setItem(key, value)
  } catch {
    /* local copy is enough */
  }
}

/**
 * `photo_url` of the WebAppUser in initData (only sent for some launch types). Only Telegram's
 * own public image hosts are accepted; anything else falls back to our avatar endpoint.
 */
export function telegramPhotoUrl(): string | null {
  const raw = initData()
  if (!raw) return null
  try {
    const user = JSON.parse(new URLSearchParams(raw).get('user') ?? 'null') as {
      photo_url?: unknown
    } | null
    const url = user?.photo_url
    if (typeof url === 'string' && /^https:\/\/(t\.me|([a-z0-9-]+\.)?telegram\.org)\//i.test(url))
      return url
  } catch {
    /* malformed initData: no photo */
  }
  return null
}
