import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router'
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
import { api, type Person, type Punch, showTime } from '@/lib/api'

const PAGE_SIZE = 50
// Chosen on the K20's keypad; it records 255 when nobody chooses one.
const STATES = ['Check-in', 'Check-out', 'Break out', 'Break in', 'Overtime in', 'Overtime out']

export function Attendance() {
  const [params, setParams] = useSearchParams()
  const page = Math.max(1, Number(params.get('page')) || 1)
  const filters = new URLSearchParams()
  for (const key of ['user_id', 'from', 'to']) {
    const value = params.get(key)
    if (value) filters.set(key, value)
  }
  const query = new URLSearchParams(filters)
  if (page > 1) query.set('page', String(page))

  const people = useQuery({ queryKey: ['people'], queryFn: () => api<Person[]>('/api/people') })
  const punches = useQuery({
    queryKey: ['punches', query.toString()],
    queryFn: () => api<{ items: Punch[]; total: number }>(`/api/punches?${query}`),
    placeholderData: keepPreviousData,
  })
  const pages = Math.max(1, Math.ceil((punches.data?.total ?? 0) / PAGE_SIZE))
  const options = [
    { value: '', label: 'Everyone' },
    ...(people.data ?? []).map((p) => ({ value: p.user_id, label: `${p.name} (${p.user_id})` })),
  ]

  function setFilter(key: string, value: string) {
    const next = new URLSearchParams(filters)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next)
  }

  function goTo(target: number) {
    const next = new URLSearchParams(filters)
    if (target > 1) next.set('page', String(target))
    setParams(next)
  }

  return (
    <>
      <PageHeader title="Attendance">
        <a className={buttonVariants()} href={`/api/punches.csv?${filters}`} download>
          Export CSV
        </a>
      </PageHeader>
      <div className="flex flex-wrap items-end gap-4">
        <div className="flex flex-col gap-2">
          <Label htmlFor="person">Person</Label>
          <Select
            items={options}
            value={params.get('user_id') ?? ''}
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
        <div className="flex flex-col gap-2">
          <Label htmlFor="from">From</Label>
          <Input
            id="from"
            type="date"
            value={params.get('from') ?? ''}
            onChange={(e) => setFilter('from', e.target.value)}
          />
        </div>
        <div className="flex flex-col gap-2">
          <Label htmlFor="to">To</Label>
          <Input
            id="to"
            type="date"
            value={params.get('to') ?? ''}
            onChange={(e) => setFilter('to', e.target.value)}
          />
        </div>
        {filters.size > 0 && (
          <Button variant="outline" onClick={() => setParams({})}>
            Clear filters
          </Button>
        )}
      </div>
      {punches.isPending && <Skeleton className="h-48" />}
      {punches.error && <LoadError error={punches.error} onRetry={() => punches.refetch()} />}
      {punches.data && !punches.error && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Time</TableHead>
                <TableHead>Person</TableHead>
                <TableHead>ID</TableHead>
                <TableHead>State on device</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {punches.data.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4}>No punches match.</TableCell>
                </TableRow>
              )}
              {punches.data.items.map((p) => (
                <TableRow key={`${p.user_id} ${p.timestamp}`}>
                  <TableCell>{showTime(p.timestamp)}</TableCell>
                  <TableCell>{p.name || '—'}</TableCell>
                  <TableCell>{p.user_id}</TableCell>
                  <TableCell>{p.punch === 255 ? '—' : (STATES[p.punch] ?? `Code ${p.punch}`)}</TableCell>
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
