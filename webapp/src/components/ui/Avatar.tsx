import clsx from 'clsx'
import { useEffect, useMemo, useState } from 'react'
import { initialsOf } from '@/lib/name'
import { Icon } from './Icon'

/**
 * Round avatar with a fixed box (no layout shift): initials or a neutral user icon underneath,
 * the photo fades in on top once loaded. Sources are tried in order; a failing one is skipped,
 * and when none loads the initials simply stay visible.
 */
export function Avatar({
  name,
  sources,
  size = 48,
  className,
}: {
  name: string | null | undefined
  sources: (string | null | undefined)[]
  size?: number
  className?: string
}) {
  const list = useMemo(() => sources.filter((s): s is string => !!s), [sources])
  const key = list.join('|')
  const [index, setIndex] = useState(0)
  const [loaded, setLoaded] = useState(false)
  useEffect(() => {
    setIndex(0)
    setLoaded(false)
  }, [key])
  const src = list[index]
  const initials = initialsOf(name)

  return (
    <span
      className={clsx(
        'bg-accent font-display text-on-accent relative inline-grid shrink-0 place-items-center overflow-hidden rounded-full font-bold select-none',
        className,
      )}
      style={{
        width: size,
        height: size,
        fontSize: Math.round(size * (initials.length > 1 ? 0.36 : 0.42)),
      }}
      data-testid="avatar"
    >
      {initials ? (
        <span aria-hidden="true">{initials}</span>
      ) : (
        <Icon name="user" size={Math.round(size * 0.5)} data-testid="avatar-icon" />
      )}
      {src && (
        <img
          key={src}
          src={src}
          alt=""
          width={size}
          height={size}
          loading="lazy"
          decoding="async"
          referrerPolicy="no-referrer"
          draggable={false}
          onLoad={() => setLoaded(true)}
          onError={() => {
            setLoaded(false)
            setIndex((i) => i + 1)
          }}
          className={clsx(
            'absolute inset-0 size-full object-cover transition-opacity duration-200',
            loaded ? 'opacity-100' : 'opacity-0',
          )}
        />
      )}
    </span>
  )
}
