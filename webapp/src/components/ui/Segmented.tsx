import clsx from 'clsx'
import { haptic } from '@/lib/telegram'

export function Segmented<T extends string>({
  value,
  options,
  onChange,
  label,
}: {
  value: T
  options: { value: T; label: string }[]
  onChange: (v: T) => void
  label: string
}) {
  return (
    <div role="radiogroup" aria-label={label} className="bg-surface-2 flex rounded-md p-1">
      {options.map((o) => (
        <button
          key={o.value}
          role="radio"
          aria-checked={value === o.value}
          type="button"
          onClick={() => {
            haptic.select()
            onChange(o.value)
          }}
          className={clsx(
            'min-h-11 flex-1 rounded-sm px-3 text-sm font-semibold transition',
            value === o.value ? 'bg-surface text-ink shadow-card' : 'text-muted',
          )}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}
