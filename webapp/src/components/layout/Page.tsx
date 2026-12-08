import clsx from 'clsx'
import { m as motion } from 'framer-motion'
import type { ReactNode } from 'react'
import { useNavigate } from 'react-router-dom'
import { Icon } from '@/components/ui/Icon'
import { useT } from '@/i18n'
import { inTelegram } from '@/lib/telegram'

export function Page({
  title,
  subtitle,
  back,
  actions,
  children,
  className,
  bottomPad = true,
}: {
  title?: ReactNode
  subtitle?: ReactNode
  back?: boolean
  actions?: ReactNode
  children: ReactNode
  className?: string
  bottomPad?: boolean
}) {
  const navigate = useNavigate()
  const t = useT()
  const showBack = back && !inTelegram()
  return (
    <motion.main
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, ease: [0.22, 1, 0.36, 1] }}
      className={clsx('safe-top mx-auto w-full max-w-xl px-4', bottomPad && 'pb-28', className)}
    >
      {(title || showBack || actions) && (
        <header className="flex items-start gap-3 pt-4 pb-5">
          {showBack && (
            <button
              type="button"
              aria-label={t('common.back')}
              onClick={() => navigate(-1)}
              className="bg-surface-2 -ml-1 grid size-11 shrink-0 place-items-center rounded-full"
            >
              <Icon name="chevronLeft" />
            </button>
          )}
          <div className="min-w-0 flex-1">
            {title && <h1 className="font-display text-title leading-tight font-bold">{title}</h1>}
            {subtitle && <p className="text-muted mt-1 text-sm">{subtitle}</p>}
          </div>
          {actions}
        </header>
      )}
      {children}
    </motion.main>
  )
}
