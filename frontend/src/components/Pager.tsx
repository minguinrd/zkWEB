import { Button } from '@/components/ui/button'

const PAGE_SIZE = 50 // same as in the backend's main.py

type Props = { page: number; total: number; goTo: (page: number) => void }

export function Pager({ page, total, goTo }: Props) {
  const pages = Math.max(1, Math.ceil(total / PAGE_SIZE))
  return (
    <div className="flex items-center justify-end gap-2 text-sm">
      <span>
        Page {page} of {pages}
      </span>
      <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => goTo(page - 1)}>
        Previous
      </Button>
      <Button variant="outline" size="sm" disabled={page >= pages} onClick={() => goTo(page + 1)}>
        Next
      </Button>
    </div>
  )
}
