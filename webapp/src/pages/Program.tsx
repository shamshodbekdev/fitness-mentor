import { Link, useParams } from 'react-router-dom'
import { useProgram } from '@/api/hooks'
import { Row } from '@/components/content/LockedRow'
import { Page } from '@/components/layout/Page'
import { Icon } from '@/components/ui/Icon'
import { ProgressRing } from '@/components/ui/Progress'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useToast } from '@/store/toast'
import { useT } from '@/i18n'

export default function ProgramPage() {
  const { slug = 'mass' } = useParams()
  const t = useT()
  const program = useProgram(slug)
  const toast = useToast((s) => s.show)

  return (
    <Page back title={program.data?.title} subtitle={program.data?.description}>
      {program.isPending ? (
        <ListSkeleton rows={4} height="h-24" />
      ) : program.isError ? (
        <ErrorState onRetry={() => void program.refetch()} />
      ) : (
        <>
          <div className="bg-surface-2 mb-5 flex items-center gap-4 rounded-lg p-4">
            <ProgressRing value={program.data.done} total={program.data.total} size={64} />
            <div>
              <p className="font-semibold">
                {t('program.progress', { done: program.data.done, total: program.data.total })}
              </p>
              {!program.data.has_access && (
                <Link
                  to="/paywall"
                  className="text-accent-ink mt-1 inline-flex items-center gap-1 text-sm font-semibold"
                >
                  <Icon name="crown" size={14} /> {t('program.paywallHint')}
                </Link>
              )}
            </div>
          </div>
          <div className="space-y-3">
            {program.data.weeks.map((w) => (
              <Row
                key={w.id}
                to={`/goal/${slug}/week/${w.number}`}
                locked={!w.open}
                lockReason={w.lock}
                onLockedClick={() => toast(t('program.lockedWeek'))}
              >
                <ProgressRing value={w.done} total={w.total} size={52} label={`${w.number}`} />
                <div className="min-w-0 flex-1">
                  <p className="font-display font-bold">{t('program.week', { n: w.number })}</p>
                  <p className="text-muted text-sm">
                    {w.title} · {t('program.progress', { done: w.done, total: w.total })}
                  </p>
                </div>
              </Row>
            ))}
          </div>
        </>
      )}
    </Page>
  )
}
