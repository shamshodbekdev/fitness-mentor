import { useParams } from 'react-router-dom'
import { useShopping } from '@/api/hooks'
import { Page } from '@/components/layout/Page'
import { ListSkeleton } from '@/components/ui/Skeleton'
import { EmptyState, ErrorState } from '@/components/ui/States'
import { useT } from '@/i18n'

const kg = (g: number) => (g >= 1000 ? `${(g / 1000).toFixed(1)} kg` : `${g} g`)

export default function ShoppingPage() {
  const { slug = 'mass' } = useParams()
  const t = useT()
  const q = useShopping(slug)
  return (
    <Page back title={t('nutrition.shopping')}>
      {q.isPending ? (
        <ListSkeleton rows={8} height="h-12" />
      ) : q.isError ? (
        <ErrorState onRetry={() => void q.refetch()} />
      ) : q.data.locked || q.data.items.length === 0 ? (
        <EmptyState icon="lock" title={t('program.paywallHint')} />
      ) : (
        <ul className="divide-line border-line bg-surface divide-y rounded-lg border px-4">
          {q.data.items.map((i) => (
            <li key={i.food} className="flex min-h-12 items-center justify-between gap-3 text-sm">
              <label className="flex items-center gap-3">
                <input type="checkbox" className="size-5 accent-[#c6ff3d]" />
                {i.food}
              </label>
              <span className="tabular font-semibold">{kg(i.grams)}</span>
            </li>
          ))}
        </ul>
      )}
    </Page>
  )
}
