import clsx from 'clsx'
import type { HTMLAttributes } from 'react'

export function Card({ className, ...rest }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={clsx('border-line bg-surface shadow-card rounded-lg border', className)}
      {...rest}
    />
  )
}
