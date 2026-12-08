import { m as motion } from 'framer-motion'
import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { usePaywall } from '@/api/hooks'
import { Page } from '@/components/layout/Page'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Icon } from '@/components/ui/Icon'
import { Skeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useMainButton } from '@/hooks/telegram'
import { formatNumber, useT, type TKey } from '@/i18n'
import { useAppStore } from '@/store/app'

const BENEFITS: TKey[] = ['paywall.b1', 'paywall.b2', 'paywall.b3', 'paywall.b4']

export default function PaywallPage() {
  const t = useT()
  const lang = useAppStore((s) => s.lang)
  const navigate = useNavigate()
  const q = usePaywall()
  const native = useMainButton({
    text: t('paywall.cta'),
    visible: !!q.data && !q.data.has_access,
    onClick: () => navigate('/payment'),
  })
  useEffect(() => {
    if (q.data?.has_access) navigate('/', { replace: true })
  }, [q.data?.has_access, navigate])

  return (
    <Page back bottomPad={!native}>
      {q.isPending ? (
        <div className="space-y-4 pt-4">
          <Skeleton className="h-56 rounded-xl" />
          <Skeleton className="h-40" />
        </div>
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <>
          <section className="relative mt-2 overflow-hidden rounded-xl bg-[#0b0d10] p-6 text-center text-white ring-1 ring-white/10">
            <div
              aria-hidden="true"
              className="bg-accent/35 absolute -top-20 left-1/2 size-64 -translate-x-1/2 rounded-full blur-3xl"
            />
            <div className="relative">
              <motion.div
                initial={{ scale: 0.6, rotate: -12 }}
                animate={{ scale: 1, rotate: 0 }}
                className="bg-accent text-on-accent shadow-glow mx-auto grid size-16 place-items-center rounded-full"
              >
                <Icon name="crown" size={30} />
              </motion.div>
              <h1 className="font-display mt-4 text-[26px] leading-tight font-bold">
                {t('paywall.title')}
              </h1>
              <p className="mt-2 text-sm text-white/70">{t('paywall.subtitle')}</p>
              <div className="mt-5 flex items-baseline justify-center gap-2">
                {q.data.old_price && (
                  <span className="tabular text-white/40 line-through">
                    {formatNumber(q.data.old_price, lang)}
                  </span>
                )}
                <span className="tabular font-display text-4xl font-bold">
                  {formatNumber(q.data.price, lang)}
                </span>
                <span className="text-white/70">{t('common.som')}</span>
              </div>
              <p className="mt-1 text-xs tracking-wide text-white/50 uppercase">
                {t('paywall.oneTime')}
              </p>
              {q.data.demo && (
                <div className="mt-3">
                  <Badge tone="warning">{t('common.demo')}</Badge>
                </div>
              )}
            </div>
          </section>

          <ul className="mt-5 space-y-2">
            {BENEFITS.map((b, i) => (
              <motion.li
                key={b}
                initial={{ opacity: 0, x: -8 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.06 * i }}
                className="bg-surface flex items-center gap-3 rounded-md p-3.5"
              >
                <span className="bg-accent text-on-accent grid size-7 shrink-0 place-items-center rounded-full">
                  <Icon name="check" size={15} strokeWidth={3} />
                </span>
                <span className="text-sm font-medium">{t(b)}</span>
              </motion.li>
            ))}
          </ul>
          {!native && (
            <Button block className="mt-6" onClick={() => navigate('/payment')}>
              {t('paywall.cta')}
            </Button>
          )}
        </>
      )}
    </Page>
  )
}
