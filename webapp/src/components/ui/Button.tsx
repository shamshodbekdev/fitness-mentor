import clsx from 'clsx'
import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { haptic } from '@/lib/telegram'

type Variant = 'primary' | 'secondary' | 'ghost'

export function Button({
  variant = 'primary',
  block,
  loading,
  icon,
  className,
  children,
  onClick,
  disabled,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: Variant
  block?: boolean
  loading?: boolean
  icon?: ReactNode
}) {
  return (
    <button
      type="button"
      disabled={disabled || loading}
      onClick={(e) => {
        haptic.tap()
        onClick?.(e)
      }}
      className={clsx(
        'relative inline-flex min-h-12 items-center justify-center gap-2 rounded-md px-5 text-[15px] font-semibold transition active:scale-[0.98] disabled:opacity-50',
        variant === 'primary' && 'bg-accent text-on-accent shadow-glow',
        variant === 'secondary' && 'bg-surface-2 text-ink',
        variant === 'ghost' && 'text-ink',
        block && 'w-full',
        className,
      )}
      {...rest}
    >
      {loading ? (
        <span className="size-5 animate-spin rounded-full border-2 border-current border-t-transparent" />
      ) : (
        icon
      )}
      {children}
    </button>
  )
}
