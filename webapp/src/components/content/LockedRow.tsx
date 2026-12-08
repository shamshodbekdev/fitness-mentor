import clsx from 'clsx'
import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'
import { Icon } from '@/components/ui/Icon'
import { haptic } from '@/lib/telegram'

/** A list row that routes to `to`, or to the paywall / shows nothing when locked. */
export function Row({
  to,
  locked,
  lockReason,
  onLockedClick,
  children,
  className,
}: {
  to: string
  locked?: boolean
  lockReason?: string | null
  onLockedClick?: () => void
  children: ReactNode
  className?: string
}) {
  const cls = clsx(
    'flex items-center gap-4 rounded-lg border border-line bg-surface p-4 shadow-card transition active:scale-[0.99]',
    locked && 'opacity-60',
    className,
  )
  if (locked && lockReason !== 'paywall') {
    return (
      <button
        type="button"
        className={clsx(cls, 'w-full text-left')}
        onClick={() => {
          haptic.warn()
          onLockedClick?.()
        }}
      >
        {children}
        <Icon name="lock" className="text-muted shrink-0" size={18} />
      </button>
    )
  }
  return (
    <Link to={locked ? '/paywall' : to} className={cls} onClick={() => haptic.tap()}>
      {children}
      <Icon name={locked ? 'lock' : 'chevronRight'} className="text-muted shrink-0" size={18} />
    </Link>
  )
}
