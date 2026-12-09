import clsx from 'clsx'
import { m as motion } from 'framer-motion'
import { useMemo } from 'react'
import { Link } from 'react-router-dom'
import { useGoals, useMe, useUpdateMe } from '@/api/hooks'
import type { Goal } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Avatar } from '@/components/ui/Avatar'
import { Badge } from '@/components/ui/Badge'
import { Icon, type IconName } from '@/components/ui/Icon'
import { ProgressRing } from '@/components/ui/Progress'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useT } from '@/i18n'
import { greetingName } from '@/lib/name'
import { haptic, telegramPhotoUrl } from '@/lib/telegram'
import { resolvedTheme, useAppStore } from '@/store/app'

const DEFAULT_ART = {
  icon: 'dumbbell' as IconName,
  gradient: 'from-[#c6ff3d]/25 via-[#c6ff3d]/5 to-transparent',
}
const GOAL_ART: Record<string, { icon: IconName; gradient: string }> = {
  mass: { icon: 'dumbbell', gradient: 'from-[#c6ff3d]/25 via-[#c6ff3d]/5 to-transparent' },
  loss: { icon: 'flame', gradient: 'from-[#ff7a45]/25 via-[#ff7a45]/5 to-transparent' },
  farma: { icon: 'shield', gradient: 'from-[#8b7bff]/25 via-[#8b7bff]/5 to-transparent' },
}

function Header() {
  const t = useT()
  const { data: me } = useMe()
  const lang = useAppStore((s) => s.lang)
  const setLang = useAppStore((s) => s.setLang)
  const theme = useAppStore((s) => s.theme)
  const systemDark = useAppStore((s) => s.systemDark)
  const setTheme = useAppStore((s) => s.setTheme)
  const update = useUpdateMe()
  const mode = resolvedTheme({ theme, systemDark })
  const photo = useMemo(() => telegramPhotoUrl(), [])
  const sources = useMemo(() => [photo, me?.avatar_url], [photo, me?.avatar_url])

  return (
    <header className="flex items-center gap-3 pt-4 pb-6">
      <Avatar name={me?.first_name} sources={sources} size={48} />
      <div className="min-w-0 flex-1">
        <p className="font-display truncate text-lg font-bold">
          {t('home.hello', { name: greetingName(me?.first_name) || '👋' })}
        </p>
        <p className="text-muted text-sm">{t('home.subtitle')}</p>
      </div>
      <button
        type="button"
        aria-label={t('profile.language')}
        onClick={() => {
          haptic.select()
          const next = lang === 'uz' ? 'ru' : 'uz'
          setLang(next)
          update.mutate({ lang: next })
        }}
        className="bg-surface-2 grid size-11 place-items-center rounded-full text-xs font-bold uppercase"
      >
        {lang}
      </button>
      <button
        type="button"
        aria-label={t('profile.theme')}
        onClick={() => {
          haptic.select()
          const next = mode === 'dark' ? 'light' : 'dark'
          setTheme(next)
          update.mutate({ theme: next })
        }}
        className="bg-surface-2 grid size-11 place-items-center rounded-full"
      >
        <Icon name={mode === 'dark' ? 'sun' : 'moon'} size={18} />
      </button>
    </header>
  )
}

function GoalCard({ goal, index }: { goal: Goal; index: number }) {
  const t = useT()
  const art = GOAL_ART[goal.slug] ?? DEFAULT_ART
  const to = goal.kind === 'farma' ? '/farma' : `/goal/${goal.slug}`
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.05 * index, duration: 0.35, ease: [0.22, 1, 0.36, 1] }}
    >
      <Link
        to={to}
        onClick={() => haptic.tap()}
        className="border-line bg-surface shadow-card relative block overflow-hidden rounded-xl border p-5 active:scale-[0.99]"
      >
        <div
          className={clsx('absolute inset-0 bg-gradient-to-br', art.gradient)}
          aria-hidden="true"
        />
        <div className="relative flex items-center gap-4">
          <div className="bg-bg/60 text-accent-ink grid size-14 shrink-0 place-items-center rounded-lg backdrop-blur">
            <Icon name={art.icon} size={28} />
          </div>
          <div className="min-w-0 flex-1">
            <div className="flex items-center gap-2">
              <h3 className="font-display text-[17px] font-bold">{goal.title}</h3>
              {goal.locked && (
                <span className="text-muted" aria-label={t('common.locked')}>
                  <Icon name="lock" size={15} />
                </span>
              )}
            </div>
            <p className="text-muted mt-0.5 text-sm">{goal.subtitle}</p>
          </div>
          {goal.progress && goal.progress.total > 0 ? (
            <ProgressRing
              value={goal.progress.done}
              total={goal.progress.total}
              label={`${Math.round((goal.progress.done / goal.progress.total) * 100)}%`}
            />
          ) : (
            <Icon name="chevronRight" className="text-muted" />
          )}
        </div>
      </Link>
    </motion.div>
  )
}

export default function HomePage() {
  const t = useT()
  const { data: me } = useMe()
  const goals = useGoals()

  return (
    <Page>
      <Header />

      <section className="shadow-card relative overflow-hidden rounded-xl bg-[#0b0d10] p-6 text-white">
        <div
          aria-hidden="true"
          className="bg-accent/30 absolute -top-16 -right-10 size-56 rounded-full blur-3xl"
        />
        <div aria-hidden="true" className="absolute -right-6 -bottom-8 rotate-[-18deg] opacity-10">
          <Icon name="dumbbell" size={150} strokeWidth={1.2} />
        </div>
        <div className="relative">
          <Badge tone="accent">
            <Icon name="sparkles" size={12} /> {t('home.free')}
          </Badge>
          <h2 className="font-display text-display mt-4 font-bold">{t('home.heroTitle')}</h2>
          <p className="mt-2 max-w-[28ch] text-sm text-white/70">{t('home.heroText')}</p>
        </div>
      </section>

      {me && !me.has_access && (
        <Link
          to="/paywall"
          onClick={() => haptic.tap()}
          className="border-accent/40 bg-accent/10 mt-4 flex items-center gap-4 rounded-lg border p-4"
        >
          <div className="bg-accent text-on-accent grid size-11 shrink-0 place-items-center rounded-full">
            <Icon name="crown" size={20} />
          </div>
          <div className="min-w-0 flex-1">
            <p className="font-semibold">{t('home.unlockTitle')}</p>
            <p className="text-muted text-sm">{t('home.unlockText')}</p>
          </div>
          <span className="bg-accent text-on-accent rounded-full px-3 py-1.5 text-sm font-bold">
            {t('home.unlockCta')}
          </span>
        </Link>
      )}

      <h2 className="text-muted mt-8 mb-3 text-sm font-semibold tracking-wide uppercase">
        {t('home.goals')}
      </h2>
      {goals.isPending ? (
        <div className="space-y-3">
          {[0, 1, 2].map((i) => (
            <Skeleton key={i} className="h-24 rounded-xl" />
          ))}
        </div>
      ) : goals.isError ? (
        <ErrorState onRetry={() => void goals.refetch()} />
      ) : (
        <div className="space-y-3">
          {goals.data.map((g, i) => (
            <GoalCard key={g.slug} goal={g} index={i} />
          ))}
        </div>
      )}
    </Page>
  )
}
