import { keepPreviousData, useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Button, buttonVariants } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { api, type Person } from '@/lib/api'
import { cn } from '@/lib/utils'
import { type Filters, useFilters } from '@/lib/useFilters'

const PAGE_SIZE = 50

function FilterBar({ filters, setFilter, clear }: Filters) {
  const people = useQuery({ queryKey: ['people'], queryFn: () => api<Person[]>('/api/people') })
  const options = [
    { value: '', label: 'Everyone' },
    ...(people.data ?? []).map((p) => ({ value: p.user_id, label: `${p.name} (${p.user_id})` })),
  ]
  return (
    <div className="flex flex-wrap items-end gap-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="person">Person</Label>
        <Select
          items={options}
          value={filters.get('user_id') ?? ''}
          onValueChange={(value) => setFilter('user_id', value ?? '')}
        >
          <SelectTrigger id="person" className="min-w-48">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {options.map((o) => (
              <SelectItem key={o.value} value={o.value}>
                {o.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      {(['from', 'to'] as const).map((key) => (
        <div key={key} className="flex flex-col gap-2">
          <Label htmlFor={key}>{key === 'from' ? 'From' : 'To'}</Label>
          <Input
            id={key}
            type="date"
            value={filters.get(key) ?? ''}
            onChange={(e) => setFilter(key, e.target.value)}
          />
        </div>
      ))}
      {filters.size > 0 && (
        <Button variant="outline" onClick={clear}>
          Clear filters
        </Button>
      )}
    </div>
  )
}

type Props<Row> = {
  title: string
  /** API path of the list; its exports are the same path plus an extension. */
  path: string
  columns: string[]
  children: (row: Row) => ReactNode[]
}

/** A page listing punches: filters, exports, table and paging. */
export function PunchList<Row extends Person>({ title, path, columns, children }: Props<Row>) {
  const state = useFilters()
  const { page, filters, query, goTo } = state
  const list = useQuery({
    queryKey: [path, query.toString()],
    queryFn: () => api<{ items: Row[]; total: number }>(`${path}?${query}`),
    placeholderData: keepPreviousData,
  })
  const pages = Math.max(1, Math.ceil((list.data?.total ?? 0) / PAGE_SIZE))
  const secondary = cn(buttonVariants({ variant: 'outline' })) // cn drops the overridden border

  return (
    <>
      <PageHeader title={title}>
        <div className="flex flex-wrap gap-2">
          <a
            className={secondary}
            href={`${path}.html?${filters}`}
            target="_blank"
            rel="noreferrer"
          >
            Print or PDF
          </a>
          <a className={secondary} href={`${path}.csv?${filters}`} download>
            Export CSV
          </a>
          <a className={buttonVariants()} href={`${path}.xlsx?${filters}`} download>
            Export Excel
          </a>
        </div>
      </PageHeader>
      <FilterBar {...state} />
      {list.isPending && <Skeleton className="h-48" />}
      {list.error && <LoadError error={list.error} onRetry={() => list.refetch()} />}
      {list.data && !list.error && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                {columns.map((column) => (
                  <TableHead key={column}>{column}</TableHead>
                ))}
              </TableRow>
            </TableHeader>
            <TableBody>
              {list.data.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={columns.length}>No punches match.</TableCell>
                </TableRow>
              )}
              {list.data.items.map((row, i) => (
                <TableRow key={i}>
                  {children(row).map((cell, column) => (
                    <TableCell key={columns[column]}>{cell || '—'}</TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <div className="flex items-center justify-end gap-2 text-sm">
            <span>
              Page {page} of {pages}
            </span>
            <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => goTo(page - 1)}>
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= pages}
              onClick={() => goTo(page + 1)}
            >
              Next
            </Button>
          </div>
        </>
      )}
    </>
  )
}
