import clsx from 'clsx'
import { AnimatePresence, m as motion } from 'framer-motion'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useNutrition } from '@/api/hooks'
import type { Macros, Meal } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Button } from '@/components/ui/Button'
import { Icon } from '@/components/ui/Icon'
import { ListSkeleton, Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useT } from '@/i18n'
import { haptic } from '@/lib/telegram'

function MacroBar({ m }: { m: Macros }) {
  const t = useT()
  const items = [
    { k: t('nutrition.protein'), v: m.protein, c: 'bg-accent' },
    { k: t('nutrition.fat'), v: m.fat, c: 'bg-warning' },
    { k: t('nutrition.carbs'), v: m.carbs, c: 'bg-success' },
  ]
  return (
    <div className="grid grid-cols-3 gap-2">
      {items.map((i) => (
        <div key={i.k} className="bg-surface-2 rounded-md px-3 py-2">
          <div className="text-muted flex items-center gap-1.5 text-[11px]">
            <span className={clsx('size-2 rounded-full', i.c)} />
            {i.k}
          </div>
          <p className="tabular font-display font-bold">
            {i.v}
            <span className="text-muted ml-0.5 text-xs font-normal">{t('common.g')}</span>
          </p>
        </div>
      ))}
    </div>
  )
}

function MealCard({ meal }: { meal: Meal }) {
  const t = useT()
  const [alt, setAlt] = useState(false)
  const shown = alt && meal.alternatives[0] ? meal.alternatives[0] : meal
  return (
    <article className="border-line bg-surface shadow-card rounded-lg border p-4">
      <header className="flex items-center gap-3">
        <span className="tabular bg-surface-2 rounded-sm px-2 py-1 text-xs font-semibold">
          {meal.time}
        </span>
        <h3 className="flex-1 font-semibold">
          {meal.name}
          {alt && (
            <span className="text-accent-ink ml-2 text-xs">· {t('nutrition.alternative')}</span>
          )}
        </h3>
        <span className="tabular text-sm font-bold">
          {shown.totals.kcal} <span className="text-muted font-normal">{t('common.kcal')}</span>
        </span>
      </header>
      <AnimatePresence mode="wait" initial={false}>
        <motion.ul
          key={shown.id}
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="divide-line mt-3 divide-y"
        >
          {shown.items.map((i) => (
            <li key={i.food} className="flex items-baseline justify-between gap-3 py-2 text-sm">
              <span>{i.food}</span>
              <span className="tabular text-muted shrink-0">
                {i.grams} {t('common.g')} · {i.kcal}
              </span>
            </li>
          ))}
        </motion.ul>
      </AnimatePresence>
      <p className="tabular text-muted mt-2 text-xs">
        P {shown.totals.protein} · F {shown.totals.fat} · C {shown.totals.carbs}
      </p>
      {meal.alternatives.length > 0 && (
        <button
          type="button"
          onClick={() => {
            haptic.select()
            setAlt((v) => !v)
          }}
          className="text-accent-ink mt-3 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold"
        >
          <Icon name="repeat" size={15} /> {alt ? meal.name : t('nutrition.showAlt')}
        </button>
      )}
    </article>
  )
}

export default function NutritionPage() {
  const { slug = 'mass' } = useParams()
  const t = useT()
  const q = useNutrition(slug)
  const [day, setDay] = useState(0)
  const current = q.data?.days[day]

  return (
    <Page back title={q.data?.title ?? t('nutrition.title')} subtitle={q.data?.description}>
      {q.isPending ? (
        <div className="space-y-3">
          <Skeleton className="h-12" />
          <ListSkeleton rows={4} height="h-36" />
        </div>
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <>
          <div className="no-scrollbar -mx-4 mb-4 flex gap-2 overflow-x-auto px-4" role="tablist">
            {Array.from({ length: 7 }, (_, i) => {
              const available = i < q.data.days.length
              return (
                <button
                  key={i}
                  role="tab"
                  type="button"
                  aria-selected={day === i}
                  onClick={() => {
                    haptic.select()
                    if (available) setDay(i)
                  }}
                  className={clsx(
                    'flex min-h-11 shrink-0 items-center gap-1 rounded-full px-4 text-sm font-semibold',
                    day === i ? 'bg-accent text-on-accent' : 'bg-surface-2 text-muted',
                  )}
                >
                  {!available && <Icon name="lock" size={12} />}
                  {t('nutrition.day', { n: i + 1 })}
                </button>
              )
            })}
          </div>

          {current && (
            <>
              <section className="bg-surface-2 mb-4 rounded-lg p-4">
                <div className="mb-3 flex items-baseline justify-between">
                  <span className="text-muted text-sm">{t('nutrition.total')}</span>
                  <span className="tabular font-display text-2xl font-bold">
                    {current.totals.kcal}{' '}
                    <span className="text-muted text-sm font-normal">{t('common.kcal')}</span>
                  </span>
                </div>
                <MacroBar m={current.totals} />
              </section>
              <div className="space-y-3">
                {current.meals.map((m) => (
                  <MealCard key={m.id} meal={m} />
                ))}
              </div>
            </>
          )}

          {q.data.locked ? (
            <div className="border-accent/40 bg-accent/10 mt-5 rounded-lg border p-4 text-center">
              <p className="text-sm">{t('nutrition.preview')}</p>
              <Link to="/paywall" className="mt-3 inline-block">
                <Button>{t('home.unlockCta')}</Button>
              </Link>
            </div>
          ) : (
            <Link
              to={`/goal/${slug}/shopping`}
              className="bg-surface-2 mt-5 flex min-h-12 items-center justify-center gap-2 rounded-md font-semibold"
            >
              <Icon name="cart" size={18} /> {t('nutrition.shopping')}
            </Link>
          )}
        </>
      )}
    </Page>
  )
}
