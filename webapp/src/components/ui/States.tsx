import { useT } from '@/i18n'
import { Button } from './Button'
import { Icon, type IconName } from './Icon'

export function ErrorState({ onRetry }: { onRetry?: () => void }) {
  const t = useT()
  return (
    <div className="flex flex-col items-center px-6 py-12 text-center" role="alert">
      <div className="bg-surface-2 text-danger mb-4 grid size-14 place-items-center rounded-full">
        <Icon name="info" size={26} />
      </div>
      <p className="font-semibold">{t('common.error')}</p>
      <p className="text-muted mt-1 text-sm">{t('common.errorHint')}</p>
      {onRetry && (
        <Button variant="secondary" className="mt-5" onClick={onRetry}>
          {t('common.retry')}
        </Button>
      )}
    </div>
  )
}

export function EmptyState({
  icon,
  title,
  text,
}: {
  icon: IconName
  title: string
  text?: string
}) {
  return (
    <div className="flex flex-col items-center px-6 py-10 text-center">
      <div className="bg-surface-2 text-muted mb-3 grid size-12 place-items-center rounded-full">
        <Icon name={icon} size={22} />
      </div>
      <p className="font-semibold">{title}</p>
      {text && <p className="text-muted mt-1 text-sm">{text}</p>}
    </div>
  )
}
