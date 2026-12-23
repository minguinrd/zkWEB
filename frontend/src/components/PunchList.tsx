import { keepPreviousData, useQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Pager } from '@/components/Pager'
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
import { t } from '@/lib/i18n'

function FilterBar({ filters, setFilter, clear }: Filters) {
  const people = useQuery({ queryKey: ['people'], queryFn: () => api<Person[]>('/api/people') })
  const options = [
    { value: '', label: t('Everyone') },
    ...(people.data ?? []).map((p) => ({ value: p.user_id, label: `${p.name} (${p.user_id})` })),
  ]
  return (
    <div className="flex flex-wrap items-end gap-4">
      <div className="flex flex-col gap-2 max-sm:w-full">
        <Label htmlFor="person">{t('Person')}</Label>
        <Select
          items={options}
          value={filters.get('user_id') ?? ''}
          onValueChange={(value) => setFilter('user_id', value ?? '')}
        >
          <SelectTrigger id="person" className="min-w-48 max-sm:w-full">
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
        <div key={key} className="flex min-w-36 flex-col gap-2 max-sm:flex-1">
          <Label htmlFor={key}>{key === 'from' ? t('From') : t('To')}</Label>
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
          {t('Clear filters')}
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
  const secondary = cn(buttonVariants({ variant: 'outline' })) // cn drops the overridden border

  return (
    <>
      <PageHeader title={title}>
        <div className="flex flex-wrap gap-2 max-sm:w-full max-sm:*:grow">
          <a
            className={secondary}
            href={`${path}.html?${filters}`}
            target="_blank"
            rel="noreferrer"
          >
            {t('Print or PDF')}
          </a>
          <a className={secondary} href={`${path}.csv?${filters}`} download>
            {t('Export CSV')}
          </a>
          <a className={buttonVariants()} href={`${path}.xlsx?${filters}`} download>
            {t('Export Excel')}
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
                  <TableCell colSpan={columns.length}>{t('No punches match.')}</TableCell>
                </TableRow>
              )}
              {list.data.items.map((row, i) => (
                <TableRow key={i}>
                  {children(row).map((cell, column) => (
                    <TableCell
                      key={columns[column]}
                      label={columns[column]}
                      className={cell ? undefined : 'max-md:hidden'}
                    >{cell || '—'}</TableCell>
                  ))}
                </TableRow>
              ))}
            </TableBody>
          </Table>
          <Pager page={page} total={list.data.total} goTo={goTo} />
        </>
      )}
    </>
  )
}
