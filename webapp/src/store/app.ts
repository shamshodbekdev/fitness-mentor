import { create } from 'zustand'

export type Lang = 'uz' | 'ru'
export type ThemePref = 'system' | 'light' | 'dark'

interface AppState {
  lang: Lang
  theme: ThemePref
  systemDark: boolean
  setLang: (lang: Lang) => void
  setTheme: (theme: ThemePref) => void
  setSystemDark: (dark: boolean) => void
}

export const useAppStore = create<AppState>((set) => ({
  lang: 'uz',
  theme: 'system',
  systemDark: true,
  setLang: (lang) => set({ lang }),
  setTheme: (theme) => set({ theme }),
  setSystemDark: (systemDark) => set({ systemDark }),
}))

export function resolvedTheme(s: Pick<AppState, 'theme' | 'systemDark'>): 'light' | 'dark' {
  if (s.theme === 'system') return s.systemDark ? 'dark' : 'light'
  return s.theme
}
