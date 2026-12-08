import { useQueryClient } from '@tanstack/react-query'
import clsx from 'clsx'
import { useEffect } from 'react'
import { useCheckout, usePaymentStatus } from '@/api/hooks'
import type { PaymentStatus } from '@/api/types'
import { Page } from '@/components/layout/Page'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Icon } from '@/components/ui/Icon'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { ErrorState } from '@/components/ui/States'
import { useToast } from '@/store/toast'
import { useMainButton } from '@/hooks/telegram'
import { formatNumber, useT } from '@/i18n'
import { haptic, openBotLink } from '@/lib/telegram'
import { useAppStore } from '@/store/app'

function StatusCard({ p }: { p: PaymentStatus }) {
  const t = useT()
  const map = {
    pending: {
      icon: 'clock' as const,
      cls: 'border-warning/40 bg-warning/10 text-warning',
      title: t('pay.status.pending'),
      text: t('pay.status.pendingText'),
    },
    approved: {
      icon: 'check' as const,
      cls: 'border-success/40 bg-success/10 text-success',
      title: t('pay.status.approved'),
      text: t('pay.status.approvedText'),
    },
    rejected: {
      icon: 'x' as const,
      cls: 'border-danger/40 bg-danger/10 text-danger',
      title: t('pay.status.rejected'),
      text: t('pay.status.rejectedText', { reason: p.reject_reason ?? '—' }),
    },
    cancelled: {
      icon: 'x' as const,
      cls: 'border-line bg-surface-2 text-muted',
      title: '—',
      text: '',
    },
  }[p.status]
  return (
    <div
      className={clsx('mb-5 flex gap-3 rounded-lg border p-4', map.cls)}
      role="status"
      aria-live="polite"
    >
      <Icon name={map.icon} size={22} className="mt-0.5 shrink-0" />
      <div className="text-ink">
        <p className="font-semibold">{map.title}</p>
        <p className="text-muted text-sm">{map.text}</p>
      </div>
    </div>
  )
}

export default function PaymentPage() {
  const t = useT()
  const lang = useAppStore((s) => s.lang)
  const toast = useToast((s) => s.show)
  const qc = useQueryClient()
  const q = useCheckout()
  const pending = q.data?.payment?.status === 'pending'
  const status = usePaymentStatus(pending)
  const payment = status.data ?? q.data?.payment ?? null

  useEffect(() => {
    if (payment?.status === 'approved') {
      haptic.success()
      void qc.invalidateQueries()
    }
  }, [payment?.status, qc])

  const canSend =
    !!q.data &&
    !q.data.has_access &&
    payment?.status !== 'pending' &&
    payment?.status !== 'approved'
  const send = () => q.data && openBotLink(q.data.receipt_link)
  const native = useMainButton({ text: t('pay.send'), visible: canSend, onClick: send })

  const copy = async (value: string) => {
    try {
      await navigator.clipboard.writeText(value.replace(/\s/g, ''))
    } catch {
      /* clipboard may be unavailable in some webviews */
    }
    haptic.success()
    toast(t('common.copied'))
  }

  return (
    <Page
      back
      title={t('pay.title')}
      actions={q.data?.demo ? <Badge tone="warning">{t('common.demo')}</Badge> : undefined}
      bottomPad={!native}
    >
      {q.isPending ? (
        <ListSkeleton rows={4} height="h-24" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : (
        <>
          {payment && payment.status !== 'cancelled' && <StatusCard p={payment} />}

          <section className="bg-surface-2 rounded-lg p-4">
            <p className="text-muted text-sm">{t('pay.amount')}</p>
            <div className="mt-1 flex items-center justify-between">
              <p className="tabular font-display text-3xl font-bold">
                {formatNumber(q.data.price, lang)}{' '}
                <span className="text-muted text-base font-normal">{t('common.som')}</span>
              </p>
              <button
                type="button"
                aria-label={t('common.copy')}
                onClick={() => void copy(String(q.data.price))}
                className="bg-surface grid size-11 place-items-center rounded-full"
              >
                <Icon name="copy" size={18} />
              </button>
            </div>
          </section>

          <h2 className="text-muted mt-6 mb-3 text-sm font-semibold tracking-wide uppercase">
            {t('pay.cards')}
          </h2>
          <div className="space-y-3">
            {q.data.cards.map((c) => (
              <div
                key={c.number}
                className="shadow-card relative overflow-hidden rounded-lg bg-gradient-to-br from-[#1c2027] to-[#0b0d10] p-4 text-white"
              >
                <div
                  aria-hidden="true"
                  className="bg-accent/20 absolute -top-10 -right-10 size-32 rounded-full blur-2xl"
                />
                <div className="relative flex items-center justify-between">
                  <span className="text-sm font-bold tracking-wide">{c.brand}</span>
                  <Icon name="card" size={20} className="text-white/60" />
                </div>
                <div className="relative mt-4 flex items-center justify-between gap-2">
                  <span className="tabular font-mono text-[17px] whitespace-nowrap">
                    {c.number}
                  </span>
                  <button
                    type="button"
                    aria-label={`${t('common.copy')} ${c.brand}`}
                    onClick={() => void copy(c.number)}
                    className="grid size-11 shrink-0 place-items-center rounded-full bg-white/10"
                  >
                    <Icon name="copy" size={17} />
                  </button>
                </div>
                <p className="relative mt-1 text-xs text-white/60">
                  {t('pay.holder')}: {c.holder}
                </p>
              </div>
            ))}
          </div>

          {q.data.demo && <p className="text-warning mt-3 text-xs">{t('pay.demoNote')}</p>}
          {q.data.note && <p className="text-muted mt-3 text-sm">{q.data.note}</p>}

          <h2 className="text-muted mt-6 mb-3 text-sm font-semibold tracking-wide uppercase">
            {t('pay.steps')}
          </h2>
          <ol className="space-y-2">
            {(['pay.step1', 'pay.step2', 'pay.step3', 'pay.step4'] as const).map((k, i) => (
              <li key={k} className="bg-surface flex gap-3 rounded-md p-3.5 text-sm">
                <span className="bg-accent text-on-accent grid size-6 shrink-0 place-items-center rounded-full text-xs font-bold">
                  {i + 1}
                </span>
                {t(k)}
              </li>
            ))}
          </ol>

          {!native && canSend && (
            <Button block className="mt-6" icon={<Icon name="send" size={18} />} onClick={send}>
              {t('pay.send')}
            </Button>
          )}
        </>
      )}
    </Page>
  )
}
