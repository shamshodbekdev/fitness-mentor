import { useParams } from 'react-router-dom'
import { useGoal, useMe } from '@/api/hooks'
import { Row } from '@/components/content/LockedRow'
import { Page } from '@/components/layout/Page'
import { Icon, type IconName } from '@/components/ui/Icon'
import { ProgressBar } from '@/components/ui/Progress'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useT, type TKey } from '@/i18n'

const SECTIONS: Record<
  string,
  { icon: IconName; title: TKey; text: TKey; path: (s: string) => string }
> = {
  workout: {
    icon: 'dumbbell',
    title: 'section.workout',
    text: 'section.workout.text',
    path: (s) => `/goal/${s}/program`,
  },
  nutrition: {
    icon: 'meal',
    title: 'section.nutrition',
    text: 'section.nutrition.text',
    path: (s) => `/goal/${s}/nutrition`,
  },
  supplements: {
    icon: 'pill',
    title: 'section.supplements',
    text: 'section.supplements.text',
    path: () => '/supplements',
  },
}

export default function GoalPage() {
  const { slug = 'mass' } = useParams()
  const t = useT()
  const goal = useGoal(slug)
  const { data: me } = useMe()

  return (
    <Page back title={goal.data?.title} subtitle={goal.data?.subtitle}>
      {goal.isPending ? (
        <ListSkeleton rows={3} height="h-24" />
      ) : goal.isError ? (
        <ErrorState onRetry={() => void goal.refetch()} />
      ) : (
        <div className="space-y-3">
          {me?.profile?.target_kcal && (
            <div className="bg-surface-2 mb-2 flex items-center gap-2 rounded-md px-4 py-3 text-sm">
              <Icon name="flame" size={16} className="text-accent-ink" />
              {t('nutrition.yourTarget', { kcal: me.profile.target_kcal })}
            </div>
          )}
          {goal.data.sections.map((s) => {
            const meta = SECTIONS[s.key]
            if (!meta) return null
            return (
              <Row
                key={s.key}
                to={meta.path(slug)}
                locked={s.locked && s.key !== 'nutrition'}
                lockReason="paywall"
              >
                <div className="bg-accent/15 text-accent-ink grid size-12 shrink-0 place-items-center rounded-md">
                  <Icon name={meta.icon} size={24} />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <p className="font-semibold">{t(meta.title)}</p>
                    {s.locked && <Icon name="lock" size={14} className="text-muted" />}
                  </div>
                  <p className="text-muted text-sm">{t(meta.text)}</p>
                  {s.progress && s.progress.total > 0 && (
                    <div className="mt-2.5 flex items-center gap-3">
                      <ProgressBar value={s.progress.done} total={s.progress.total} />
                      <span className="tabular text-muted text-xs">
                        {s.progress.done}/{s.progress.total}
                      </span>
                    </div>
                  )}
                </div>
              </Row>
            )
          })}
        </div>
      )}
    </Page>
  )
}
