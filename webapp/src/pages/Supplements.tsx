import { useSupplements } from '@/api/hooks'
import { Page } from '@/components/layout/Page'
import { Icon } from '@/components/ui/Icon'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useT } from '@/i18n'

export default function SupplementsPage() {
  const t = useT()
  const q = useSupplements()
  return (
    <Page back title={t('supplements.title')}>
      <div className="border-warning/30 bg-warning/10 mb-4 flex gap-3 rounded-md border p-3 text-sm">
        <Icon name="info" size={18} className="text-warning mt-0.5 shrink-0" />
        <p>{t('supplements.disclaimer')}</p>
      </div>
      {q.isPending ? (
        <ListSkeleton rows={4} height="h-40" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <div className="space-y-3">
          {q.data.map((s) => (
            <article
              key={s.slug}
              className="border-line bg-surface shadow-card rounded-lg border p-4"
            >
              <h2 className="font-display flex items-center gap-3 font-bold">
                <span
                  className="bg-surface-2 grid size-10 place-items-center rounded-md text-xl"
                  aria-hidden="true"
                >
                  {s.icon}
                </span>
                {s.title}
              </h2>
              <p className="text-muted mt-3 text-sm">{s.what}</p>
              <dl className="mt-3 grid gap-2 text-sm">
                <div className="bg-surface-2 rounded-md p-3">
                  <dt className="text-accent-ink text-xs font-semibold uppercase">
                    {t('supplements.when')}
                  </dt>
                  <dd className="mt-0.5">{s.when}</dd>
                </div>
                <div className="bg-surface-2 rounded-md p-3">
                  <dt className="text-accent-ink text-xs font-semibold uppercase">
                    {t('supplements.dose')}
                  </dt>
                  <dd className="mt-0.5">{s.dose}</dd>
                </div>
                {s.notes && (
                  <div className="bg-surface-2 rounded-md p-3">
                    <dt className="text-muted text-xs font-semibold uppercase">
                      {t('supplements.notes')}
                    </dt>
                    <dd className="text-muted mt-0.5">{s.notes}</dd>
                  </div>
                )}
              </dl>
            </article>
          ))}
        </div>
      )}
    </Page>
  )
}
