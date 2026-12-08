import { useParams } from 'react-router-dom'
import { useWeek } from '@/api/hooks'
import { Row } from '@/components/content/LockedRow'
import { Page } from '@/components/layout/Page'
import { Icon } from '@/components/ui/Icon'
import { ProgressBar } from '@/components/ui/Progress'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useToast } from '@/store/toast'
import { useT } from '@/i18n'

export default function WeekPage() {
  const { slug = 'mass', week = '1' } = useParams()
  const w = Number(week)
  const t = useT()
  const q = useWeek(slug, w)
  const toast = useToast((s) => s.show)

  return (
    <Page back title={t('program.week', { n: w })} subtitle={q.data?.title}>
      {q.isPending ? (
        <ListSkeleton rows={4} height="h-24" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <div className="space-y-3">
          {q.data.days.map((d) => (
            <Row
              key={d.id}
              to={`/goal/${slug}/week/${w}/day/${d.number}`}
              locked={!d.open}
              lockReason={d.lock}
              onLockedClick={() => toast(t('program.lockedWeek'))}
            >
              <div className="bg-surface-2 font-display grid size-12 shrink-0 place-items-center rounded-md text-lg font-bold">
                {d.done === d.total && d.total > 0 ? (
                  <Icon name="check" className="text-accent-ink" />
                ) : (
                  d.number
                )}
              </div>
              <div className="min-w-0 flex-1">
                <p className="font-semibold">
                  {t('program.day', { n: d.number })} · {d.title}
                </p>
                <div className="mt-2 flex items-center gap-3">
                  <ProgressBar value={d.done} total={d.total} />
                  <span className="tabular text-muted shrink-0 text-xs">
                    {d.done}/{d.total}
                  </span>
                </div>
              </div>
            </Row>
          ))}
        </div>
      )}
    </Page>
  )
}
