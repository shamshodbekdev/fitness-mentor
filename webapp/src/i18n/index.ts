import { useCallback } from 'react'
import { useAppStore, type Lang } from '@/store/app'
import { ru } from './ru'
import { uz, type Dict } from './uz'

const dicts: Record<Lang, Dict> = { uz, ru }
export type TKey = keyof Dict

export function translate(lang: Lang, key: TKey, vars?: Record<string, string | number>): string {
  let s: string = dicts[lang][key] ?? uz[key] ?? key
  if (vars) for (const [k, v] of Object.entries(vars)) s = s.replaceAll(`{${k}}`, String(v))
  return s
}

export function useT() {
  const lang = useAppStore((s) => s.lang)
  return useCallback(
    (key: TKey, vars?: Record<string, string | number>) => translate(lang, key, vars),
    [lang],
  )
}

export function formatNumber(n: number, lang: Lang): string {
  return new Intl.NumberFormat(lang === 'ru' ? 'ru-RU' : 'uz-UZ').format(n).replace(/,/g, ' ')
}
