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

export function Accounts() {
  const queryClient = useQueryClient()
  const accounts = useQuery({
    queryKey: ['accounts'],
    queryFn: () => api<Account[]>('/api/accounts'),
  })

  async function remove(account: Account) {
    await send('DELETE', `/api/accounts/${account.id}`)
    toast.success(`Account ${account.username} deleted`)
    queryClient.invalidateQueries()
  }

  return (
    <>
      <PageHeader title="Accounts">
        <AccountDialog trigger={<Button>Add account</Button>} />
      </PageHeader>
      <p className="text-sm text-muted-foreground">
        People who can log in to this app. Viewers see and export attendance. Operators can also sync
        and manage ordinary K20 users. Administrators can do everything. The people who punch on the
        K20 are on the Users page.
      </p>
      {accounts.isPending && <Skeleton className="h-48" />}
      {accounts.error && <LoadError error={accounts.error} onRetry={() => accounts.refetch()} />}
      {accounts.data && !accounts.error && (
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Username</TableHead>
              <TableHead>Role</TableHead>
              <TableHead>
                <span className="sr-only">Actions</span>
              </TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {accounts.data.map((account) => (
              <TableRow key={account.id}>
                <TableCell>{account.username}</TableCell>
                <TableCell>{ROLES[account.role]}</TableCell>
                <TableCell className="flex justify-end gap-2">
                  <AccountDialog
                    account={account}
                    trigger={
                      <Button variant="outline" size="sm" aria-label={`Edit ${account.username}`}>
                        Edit
                      </Button>
                    }
                  />
                  <ConfirmDialog
                    trigger={
                      <Button
                        variant="destructive"
                        size="sm"
                        aria-label={`Delete ${account.username}`}
                      >
                        Delete
                      </Button>
                    }
                    title={`Delete ${account.username}?`}
                    description="They are logged out at once and can no longer log in."
                    confirmLabel="Delete"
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
