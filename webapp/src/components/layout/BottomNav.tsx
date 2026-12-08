import clsx from 'clsx'
import { NavLink, useLocation } from 'react-router-dom'
import { Icon, type IconName } from '@/components/ui/Icon'
import { useT, type TKey } from '@/i18n'
import { haptic } from '@/lib/telegram'

const items: { to: string; icon: IconName; label: TKey }[] = [
  { to: '/', icon: 'home', label: 'nav.home' },
  { to: '/profile', icon: 'user', label: 'nav.profile' },
]

export function BottomNav() {
  const t = useT()
  const { pathname } = useLocation()
  if (pathname !== '/' && pathname !== '/profile') return null
  return (
    <nav className="safe-bottom border-line bg-bg/85 fixed inset-x-0 bottom-0 z-40 border-t backdrop-blur-xl">
      <div className="mx-auto flex max-w-xl">
        {items.map((it) => (
          <NavLink
            key={it.to}
            to={it.to}
            end
            onClick={() => haptic.select()}
            className={({ isActive }) =>
              clsx(
                'flex min-h-14 flex-1 flex-col items-center justify-center gap-0.5 text-[11px] font-semibold',
                isActive ? 'text-accent-ink' : 'text-muted',
              )
            }
          >
            <Icon name={it.icon} size={22} />
            {t(it.label)}
          </NavLink>
        ))}
      </div>
    </nav>
  )
}
