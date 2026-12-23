import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Pager } from '@/components/Pager'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { type ActivityEntry, api, showTime } from '@/lib/api'
import { useFilters } from '@/lib/useFilters'
import { t } from '@/lib/i18n'

export function Activity() {
  const { page, query, goTo } = useFilters()
  const list = useQuery({
    queryKey: ['activity', page],
    queryFn: () => api<{ items: ActivityEntry[]; total: number }>(`/api/activity?${query}`),
    placeholderData: keepPreviousData,
  })

  return (
    <>
      <PageHeader title={t('Activity')} />
      <p className="text-sm text-muted-foreground">
        {t("Changes made through this app: K20 users, accounts, device actions and backup downloads. Changes made on the K20's own keypad are not recorded.")}
      </p>
      {list.isPending && <Skeleton className="h-48" />}
      {list.error && <LoadError error={list.error} onRetry={() => list.refetch()} />}
      {list.data && !list.error && (
        <>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t('Time')}</TableHead>
                <TableHead>{t('Account')}</TableHead>
                <TableHead>{t('Action')}</TableHead>
                <TableHead>{t('Details')}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {list.data.items.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4}>{t('Nothing recorded yet.')}</TableCell>
                </TableRow>
              )}
              {list.data.items.map((entry, i) => (
                <TableRow key={i}>
                  <TableCell label={t('Time')}>{showTime(entry.at)}</TableCell>
                  <TableCell label={t('Account')}>{entry.username}</TableCell>
                  <TableCell label={t('Action')}>{entry.action}</TableCell>
                  <TableCell label={t('Details')} className="whitespace-normal">
                    {entry.detail || '—'}
                  </TableCell>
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
