import { ru } from '@/i18n/ru'
import { uz } from '@/i18n/uz'
import { translate } from '@/i18n'

const vars = (s: string) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => m[1]).sort()

describe('i18n', () => {
  it('has identical keys and placeholders in uz and ru', () => {
    expect(Object.keys(ru).sort()).toEqual(Object.keys(uz).sort())
    for (const key of Object.keys(uz) as (keyof typeof uz)[]) {
      expect(vars(ru[key]), key).toEqual(vars(uz[key]))
    }
  })

  it('interpolates variables', () => {
    expect(translate('ru', 'program.week', { n: 3 })).toBe('Неделя 3')
    expect(translate('uz', 'program.progress', { done: 1, total: 8 })).toBe('1 / 8 mashq')
  })

  it('uses proper Uzbek typography (no ASCII apostrophes)', () => {
    for (const value of Object.values(uz)) expect(value).not.toMatch(/[A-Za-z]'[A-Za-z]/)
  })
})
