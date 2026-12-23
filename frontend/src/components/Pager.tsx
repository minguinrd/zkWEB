import { Button } from '@/components/ui/button'
import { t } from '@/lib/i18n'

const PAGE_SIZE = 50 // same as in the backend's main.py

type Props = { page: number; total: number; goTo: (page: number) => void }

export function Pager({ page, total, goTo }: Props) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  return (
    <div className="flex items-center justify-end gap-2 text-sm">
      <span>
        {t('Page {page} of {pages}', { page, pages })}
      </span>
      <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => goTo(page - 1)}>
        {t('Previous')}
      </Button>
      <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => goTo(page + 1)}>
        {t('Next')}
      </Button>
    </div>
  )
}
