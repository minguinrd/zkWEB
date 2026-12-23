import { useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { AccountDialog } from '@/components/AccountDialog'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { type Account, api, ROLES, send } from '@/lib/api'
import { t } from '@/lib/i18n'

export function Accounts() {
  const queryClient = useQueryClient()
  const accounts = useQuery({
    queryKey: ['accounts'],
    queryFn: () => api<Account[]>('/api/accounts'),
  })

  async function remove(account: Account) {
    await send('DELETE', `/api/accounts/${account.id}`)
    toast.success(t('Account {name} deleted', { name: account.username }))
    queryClient.invalidateQueries()
  }

  return (
    <>
      <PageHeader title={t('Accounts')}>
        <AccountDialog trigger={<Button>{t('Add account')}</Button>} />
      </PageHeader>
      <p className="text-sm text-muted-foreground">
        {t('People who can log in to this app. Viewers see and export attendance. Operators can also sync and manage ordinary K20 users. Administrators can do everything. The people who punch on the K20 are on the Users page.')}
      </p>
      {accounts.isPending && <Skeleton className="h-48" />}
      {accounts.error && <LoadError error={accounts.error} onRetry={() => accounts.refetch()} />}
      {accounts.data && !accounts.error && (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>{t('Username')}</TableHead>
              <TableHead>{t('Role')}</TableHead>
              <TableHead>
                <span className="sr-only">{t('Actions')}</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {accounts.data.map((account) => (
              <TableRow key={account.id}>
                <TableCell label={t('Username')}>{account.username}</TableCell>
                <TableCell label={t('Role')}>{ROLES[account.role]}</TableCell>
                <TableCell className="flex justify-end gap-2">
                  <AccountDialog
                    account={account}
                    trigger={
                      <Button variant="outline" size="sm" aria-label={t('Edit {name}', { name: account.username })}>
                        {t('Edit')}
                      </Button>
                    }
                  />
                  <ConfirmDialog
                    trigger={
                      <Button
                        variant="destructive"
                        size="sm"
                        aria-label={t('Delete {name}', { name: account.username })}
                      >
                        {t('Delete')}
                      </Button>
                    }
                    title={t('Delete {name}?', { name: account.username })}
                    description={t('They are logged out at once and can no longer log in.')}
                    confirmLabel={t('Delete')}
                    onConfirm={() => remove(account)}
                  />
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      )}
    </>
  )
}
