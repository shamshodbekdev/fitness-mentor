import clsx from 'clsx'
import { Link, useParams } from 'react-router-dom'
import { useDay } from '@/api/hooks'
import type { ExerciseItem } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Icon } from '@/components/ui/Icon'
import { ProgressBar } from '@/components/ui/Progress'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useToast } from '@/store/toast'
import { useT } from '@/i18n'
import { haptic } from '@/lib/telegram'

export function ExerciseRow({ ex, onLocked }: { ex: ExerciseItem; onLocked: () => void }) {
  const t = useT()
  const locked = ex.state === 'locked'
  const content = (
    <>
      <div
        className={clsx(
          'relative grid size-14 shrink-0 place-items-center overflow-hidden rounded-md',
          ex.state === 'done' && 'bg-accent text-on-accent',
          ex.state === 'current' && 'bg-surface-2 text-accent-ink ring-accent ring-2',
          locked && 'bg-surface-2 text-muted',
        )}
      >
        {ex.poster_url && !locked && ex.state !== 'done' && (
          <img
            src={ex.poster_url}
            alt=""
            loading="lazy"
            className="absolute inset-0 size-full object-cover opacity-40"
          />
        )}
        <span className="relative">
          {ex.state === 'done' ? (
            <Icon name="check" size={22} strokeWidth={2.6} />
          ) : locked ? (
            <Icon name="lock" size={18} />
          ) : (
            <Icon name="play" size={20} />
          )}
        </span>
      </div>
      <div className="min-w-0 flex-1">
        <p className={clsx('leading-snug font-semibold', locked && 'text-muted')}>
          <span className="tabular text-muted mr-1.5">{ex.order}.</span>
          {ex.title}
        </p>
        <p className="tabular text-muted mt-1 text-sm">
          {ex.sets} × {ex.reps} ·{' '}
          {ex.rest_seconds > 0 ? `${ex.rest_seconds} ${t('common.sec')}` : '—'}
        </p>
      </div>
      {ex.state === 'current' && (
        <span className="bg-accent text-on-accent rounded-full px-2.5 py-1 text-[11px] font-bold uppercase">
          {t('exercise.state.current')}
        </span>
      )}
    </>
  )
  const cls =
    'flex items-center gap-4 rounded-lg border border-line bg-surface p-3 shadow-card transition active:scale-[0.99]'
  if (locked) {
    if (ex.lock === 'paywall') {
      return (
        <Link to="/paywall" className={clsx(cls, 'opacity-70')} onClick={() => haptic.warn()}>
          {content}
        </Link>
      )
    }
    return (
      <button
        type="button"
        className={clsx(cls, 'w-full text-left opacity-70')}
        onClick={() => {
          haptic.warn()
          onLocked()
        }}
      >
        {content}
      </button>
    )
  }
  return (
    <Link to={`/exercise/${ex.id}`} className={cls} onClick={() => haptic.tap()}>
      {content}
    </Link>
  )
}

export default function DayPage() {
  const { slug = 'mass', week = '1', day = '1' } = useParams()
  const t = useT()
  const q = useDay(slug, Number(week), Number(day))
  const toast = useToast((s) => s.show)

  return (
    <Page
      back
      title={
        q.data
          ? `${t('program.day', { n: q.data.number })} · ${q.data.title}`
          : t('program.day', { n: day })
      }
      subtitle={t('program.week', { n: week })}
    >
      {q.isPending ? (
        <ListSkeleton rows={6} height="h-20" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <>
          <div className="mb-4 flex items-center gap-3">
            <ProgressBar value={q.data.done} total={q.data.total} />
            <span className="tabular shrink-0 text-sm font-semibold">
              {q.data.done}/{q.data.total}
            </span>
          </div>
          <div className="space-y-2.5">
            {q.data.exercises.map((ex) => (
              <ExerciseRow
                key={ex.id}
                ex={ex}
                onLocked={() =>
                  toast(t(ex.lock === 'week' ? 'exercise.locked.week' : 'exercise.locked.sequence'))
                }
              />
            ))}
          </div>
        </>
      )}
    </Page>
  )
}
