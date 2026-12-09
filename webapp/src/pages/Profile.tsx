import clsx from 'clsx'
import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  useAddWeight,
  useMe,
  useReminder,
  useSaveReminder,
  useStats,
  useUpdateMe,
  useWeights,
} from '@/api/hooks'
import type { WeightLog } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Avatar } from '@/components/ui/Avatar'
import { Button } from '@/components/ui/Button'
import { Icon, type IconName } from '@/components/ui/Icon'
import { Segmented } from '@/components/ui/Segmented'
import { Skeleton } from '@/components/ui/Skeleton'
import { EmptyState } from '@/components/ui/States'
import { useToast } from '@/store/toast'
import { useT } from '@/i18n'
import { normalizeName } from '@/lib/name'
import { haptic, openBotLink, telegramPhotoUrl } from '@/lib/telegram'
import { useAppStore, type Lang, type ThemePref } from '@/store/app'

function Stat({ icon, value, label }: { icon: IconName; value: number | string; label: string }) {
  return (
    <div className="border-line bg-surface shadow-card rounded-lg border p-3">
      <Icon name={icon} size={18} className="text-accent-ink" />
      <p className="tabular font-display mt-2 text-2xl font-bold">{value}</p>
      <p className="text-muted text-xs">{label}</p>
    </div>
  )
}

function WeightChart({ logs }: { logs: WeightLog[] }) {
  const W = 320
  const H = 120
  const pts = useMemo(() => {
    const vals = logs.map((l) => l.weight_kg)
    const min = Math.min(...vals) - 1
    const max = Math.max(...vals) + 1
    return logs.map((l, i) => ({
      x: logs.length === 1 ? W / 2 : (i / (logs.length - 1)) * (W - 16) + 8,
      y: H - 10 - ((l.weight_kg - min) / (max - min || 1)) * (H - 20),
      v: l.weight_kg,
    }))
  }, [logs])
  const line = pts.map((p, i) => `${i ? 'L' : 'M'}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')
  const area = `${line} L${pts.at(-1)?.x ?? 0},${H} L${pts[0]?.x ?? 0},${H} Z`
  const last = pts.at(-1)
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="h-32 w-full" role="img" aria-label="Weight chart">
      <defs>
        <linearGradient id="wfill" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="#c6ff3d" stopOpacity="0.35" />
          <stop offset="100%" stopColor="#c6ff3d" stopOpacity="0" />
        </linearGradient>
      </defs>
      {pts.length > 1 && <path d={area} fill="url(#wfill)" />}
      {pts.length > 1 && (
        <path d={line} fill="none" stroke="#c6ff3d" strokeWidth="2.5" strokeLinejoin="round" />
      )}
      {last && (
        <circle
          cx={last.x}
          cy={last.y}
          r="5"
          fill="#c6ff3d"
          stroke="var(--color-bg)"
          strokeWidth="2"
        />
      )}
    </svg>
  )
}

function WeightSection() {
  const t = useT()
  const logs = useWeights()
  const add = useAddWeight()
  const toast = useToast((s) => s.show)
  const latest = logs.data?.at(-1)?.weight_kg
  const [value, setValue] = useState<string>('')

  return (
    <section className="border-line bg-surface shadow-card mt-6 rounded-lg border p-4">
      <div className="flex items-baseline justify-between">
        <h2 className="font-semibold">{t('profile.weight')}</h2>
        {latest !== undefined && (
          <span className="tabular font-display text-xl font-bold">
            {latest.toFixed(1)}{' '}
            <span className="text-muted text-sm font-normal">{t('common.kg')}</span>
          </span>
        )}
      </div>
      {logs.isPending ? (
        <Skeleton className="mt-3 h-32" />
      ) : logs.data && logs.data.length > 0 ? (
        <WeightChart logs={logs.data.slice(-30)} />
      ) : (
        <EmptyState icon="scale" title={t('profile.noWeight')} />
      )}
      <form
        className="mt-3 flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          const v = Number(value.replace(',', '.'))
          if (!Number.isFinite(v) || v < 30 || v > 300) return
          add.mutate(v, {
            onSuccess: () => {
              haptic.success()
              setValue('')
              toast('✓')
            },
          })
        }}
      >
        <input
          inputMode="decimal"
          placeholder={latest ? latest.toFixed(1) : '70.0'}
          value={value}
          onChange={(e) => setValue(e.target.value)}
          aria-label={t('profile.addWeight')}
          className="border-line bg-surface-2 text-ink focus:border-accent min-h-12 w-full rounded-md border px-4 outline-none"
        />
        <Button
          type="submit"
          loading={add.isPending}
          icon={<Icon name="plus" size={18} />}
          className="shrink-0"
        >
          {t('common.save')}
        </Button>
      </form>
    </section>
  )
}

function Reminders() {
  const t = useT()
  const r = useReminder()
  const save = useSaveReminder()
  if (!r.data) return <Skeleton className="h-14" />
  const data = r.data
  return (
    <div className="flex items-center gap-3">
      <Icon name="bell" size={20} className="text-muted" />
      <span className="flex-1 font-medium">{t('profile.reminders')}</span>
      {data.enabled && (
        <input
          type="time"
          value={data.time}
          aria-label={t('profile.reminderTime')}
          onChange={(e) => save.mutate({ ...data, time: e.target.value })}
          className="bg-surface-2 text-ink min-h-11 rounded-md px-2"
        />
      )}
      <button
        type="button"
        role="switch"
        aria-checked={data.enabled}
        aria-label={t('profile.reminders')}
        onClick={() => {
          haptic.select()
          save.mutate({ ...data, enabled: !data.enabled })
        }}
        className={clsx(
          'relative h-8 w-14 rounded-full transition',
          data.enabled ? 'bg-accent' : 'bg-surface-2',
        )}
      >
        <span
          className={clsx(
            'absolute top-1 size-6 rounded-full bg-white shadow transition-all',
            data.enabled ? 'left-7' : 'left-1',
          )}
        />
      </button>
    </div>
  )
}

export default function ProfilePage() {
  const t = useT()
  const { data: me } = useMe()
  const stats = useStats()
  const update = useUpdateMe()
  const lang = useAppStore((s) => s.lang)
  const setLang = useAppStore((s) => s.setLang)
  const theme = useAppStore((s) => s.theme)
  const setTheme = useAppStore((s) => s.setTheme)
  const photo = useMemo(() => telegramPhotoUrl(), [])
  const sources = useMemo(() => [photo, me?.avatar_url], [photo, me?.avatar_url])
  const name = normalizeName(me?.first_name) || (me?.username ? `@${me.username}` : '')

  return (
    <Page title={t('profile.title')}>
      <div className="flex items-center gap-4 rounded-xl bg-[#0b0d10] p-5 text-white ring-1 ring-white/10">
        <Avatar
          name={me?.first_name}
          sources={sources}
          size={56}
          className="ring-2 ring-white/10"
        />
        <div className="min-w-0 flex-1">
          <p className="font-display truncate text-lg font-bold">{name}</p>
          <p className="text-sm text-white/60">
            {me?.username ? `@${me.username}` : `ID ${me?.tg_id ?? ''}`}
          </p>
        </div>
        <span
          className={clsx(
            'rounded-full px-3 py-1 text-xs font-bold',
            me?.has_access ? 'bg-accent text-on-accent' : 'bg-white/10',
          )}
        >
          {me?.has_access ? t('profile.access.full') : t('profile.access.trial')}
        </span>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2">
        {stats.isPending ? (
          [0, 1, 2].map((i) => <Skeleton key={i} className="h-24" />)
        ) : (
          <>
            <Stat
              icon="dumbbell"
              value={stats.data?.workouts_done ?? 0}
              label={t('profile.workouts')}
            />
            <Stat icon="flame" value={stats.data?.streak ?? 0} label={t('profile.streak')} />
            <Stat
              icon="trend"
              value={stats.data?.active_days ?? 0}
              label={t('profile.activeDays')}
            />
          </>
        )}
      </div>

      {me?.profile?.target_kcal && (
        <Link to="/onboarding" className="bg-surface-2 mt-4 flex items-center gap-3 rounded-lg p-4">
          <Icon name="flame" className="text-accent-ink" />
          <div className="flex-1">
            <p className="text-muted text-sm">{t('profile.targets')}</p>
            <p className="tabular font-semibold">
              {me.profile.target_kcal} {t('common.kcal')} · P {me.profile.protein_g} · F{' '}
              {me.profile.fat_g} · C {me.profile.carbs_g}
            </p>
          </div>
          <Icon name="chevronRight" className="text-muted" />
        </Link>
      )}

      <WeightSection />

      <section className="border-line bg-surface shadow-card mt-6 space-y-4 rounded-lg border p-4">
        <h2 className="font-semibold">{t('profile.settings')}</h2>
        <div>
          <p className="text-muted mb-2 flex items-center gap-2 text-sm">
            <Icon name="globe" size={16} /> {t('profile.language')}
          </p>
          <Segmented<Lang>
            label={t('profile.language')}
            value={lang}
            options={[
              { value: 'uz', label: "O'zbekcha" },
              { value: 'ru', label: 'Русский' },
            ]}
            onChange={(v) => {
              setLang(v)
              update.mutate({ lang: v })
            }}
          />
        </div>
        <div>
          <p className="text-muted mb-2 flex items-center gap-2 text-sm">
            <Icon name="moon" size={16} /> {t('profile.theme')}
          </p>
          <Segmented<ThemePref>
            label={t('profile.theme')}
            value={theme}
            options={[
              { value: 'system', label: t('profile.theme.system') },
              { value: 'light', label: t('profile.theme.light') },
              { value: 'dark', label: t('profile.theme.dark') },
            ]}
            onChange={(v) => {
              setTheme(v)
              update.mutate({ theme: v })
            }}
          />
        </div>
        <Reminders />
      </section>

      <div className="mt-4 space-y-2">
        {!me?.has_access && (
          <Link
            to="/paywall"
            className="border-accent/40 bg-accent/10 flex min-h-14 items-center gap-3 rounded-lg border px-4 font-semibold"
          >
            <Icon name="crown" className="text-accent-ink" />{' '}
            <span className="flex-1">{t('home.unlockTitle')}</span>
            <Icon name="chevronRight" className="text-muted" />
          </Link>
        )}
        <button
          type="button"
          onClick={() => me && openBotLink(`https://t.me/${me.bot_username}?start=support`)}
          className="border-line bg-surface flex min-h-14 w-full items-center gap-3 rounded-lg border px-4 text-left font-semibold"
        >
          <Icon name="message" className="text-muted" />{' '}
          <span className="flex-1">{t('profile.support')}</span>
          <Icon name="chevronRight" className="text-muted" />
        </button>
      </div>
    </Page>
  )
}
