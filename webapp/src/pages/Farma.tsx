import { Link } from 'react-router-dom'
import { useFarma } from '@/api/hooks'
import { Page } from '@/components/layout/Page'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Icon } from '@/components/ui/Icon'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useT } from '@/i18n'

export default function FarmaPage() {
  const t = useT()
  const q = useFarma()
  return (
    <Page back title={t('farma.title')} subtitle={t('farma.subtitle')}>
      <div className="border-danger/30 bg-danger/10 mb-4 flex gap-3 rounded-md border p-3 text-sm">
        <Icon name="shield" size={18} className="text-danger mt-0.5 shrink-0" />
        <p>{t('farma.disclaimer')}</p>
      </div>
      {q.isPending ? (
        <ListSkeleton rows={3} height="h-40" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <>
          <div className="space-y-4">
            {q.data.sections.map((s) => (
              <section
                key={s.section}
                className="border-line bg-surface shadow-card rounded-lg border p-4"
              >
                <h2 className="font-display font-bold">{t(`farma.section.${s.section}`)}</h2>
                <div className="mt-3 grid grid-cols-2 gap-2">
                  {s.tiers.map((tier) => (
                    <div key={tier.tier} className="bg-surface-2 rounded-md p-3">
                      <div className="flex items-center justify-between">
                        <Badge tone={tier.tier === 'premium' ? 'accent' : 'neutral'}>
                          {t(`farma.tier.${tier.tier}`)}
                        </Badge>
                        {q.data.locked ? (
                          <Icon name="lock" size={15} className="text-muted" />
                        ) : (
                          !tier.published && (
                            <span className="text-muted text-[11px]">{t('common.soon')}</span>
                          )
                        )}
                      </div>
                      <p className="text-muted mt-2 text-xs">
                        {q.data.locked ? t('common.locked') : (tier.body ?? t('farma.placeholder'))}
                      </p>
                    </div>
                  ))}
                </div>
              </section>
            ))}
          </div>
          {q.data.locked && (
            <Link to="/paywall" className="mt-5 block">
              <Button block icon={<Icon name="crown" size={18} />}>
                {t('home.unlockCta')}
              </Button>
            </Link>
          )}
        </>
      )}
    </Page>
  )
}
