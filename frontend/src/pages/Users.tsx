import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Skeleton } from '@/components/ui/skeleton'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { UserDialog } from '@/components/UserDialog'
import { api, type DeviceUser, send } from '@/lib/api'
import { useCan } from '@/lib/useMe'

/** Lowercase without accents, so "pena" finds "Peña". */
const plain = (text: string) => text.normalize('NFD').replace(/\p{M}/gu, '').toLowerCase()

export function Users() {
  const isAdmin = useCan('admin')
  const [search, setSearch] = useState('')
  const queryClient = useQueryClient()
  const users = useQuery({
    queryKey: ['users'],
    queryFn: () => api<DeviceUser[]>('/api/users'),
  })

  const wanted = plain(search.trim())
  const shown = (users.data ?? []).filter(
    (u) => plain(u.name).includes(wanted) || u.user_id.includes(wanted),
  )

  async function remove(user: DeviceUser) {
    await send('DELETE', `/api/users/${encodeURIComponent(user.user_id)}`)
    toast.success(`${user.name} deleted from the K20`)
    queryClient.invalidateQueries({ queryKey: ['users'] })
  }

  return (
    <>
      <PageHeader title="Users">
        <UserDialog trigger={<Button>Add user</Button>} />
      </PageHeader>
      {users.isPending && <Skeleton className="h-48" />}
      {users.error && <LoadError error={users.error} onRetry={() => users.refetch()} />}
      {users.data && !users.error && (
        <>
          <Input
            type="search"
            aria-label="Search users"
            placeholder="Search by name or ID"
            className="max-w-sm"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>ID</TableHead>
                <TableHead>Name</TableHead>
                <TableHead>Card</TableHead>
                <TableHead>Role</TableHead>
                <TableHead>PIN</TableHead>
                <TableHead>Fingerprints</TableHead>
                <TableHead>
                  <span className="sr-only">Actions</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shown.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>{users.data.length ? 'No users match.' : 'No users on the K20 yet.'}</TableCell>
                </TableRow>
              )}
              {shown.map((user) => (
                <TableRow key={user.user_id}>
                  <TableCell>{user.user_id}</TableCell>
                  <TableCell>{user.name}</TableCell>
                  <TableCell>{user.card || '—'}</TableCell>
                  <TableCell>{user.is_admin ? 'Administrator' : user.other_role ? 'Special' : 'User'}</TableCell>
                  <TableCell>{user.has_pin ? 'Set' : 'Not set'}</TableCell>
                  <TableCell>{user.fingers.length ? `No. ${user.fingers.join(', ')}` : 'None'}</TableCell>
                  <TableCell className="flex justify-end gap-2">
                    {(isAdmin || !(user.is_admin || user.other_role)) && (
                      <>
                        <UserDialog
                          user={user}
                          trigger={
                            <Button variant="outline" size="sm" aria-label={`Edit ${user.name}`}>
                              Edit
                            </Button>
                          }
                        />
                        <ConfirmDialog
                          trigger={
                            <Button variant="destructive" size="sm" aria-label={`Delete ${user.name}`}>
                              Delete
                            </Button>
                          }
                          title={`Delete ${user.name}?`}
                          description="This removes the person and their fingerprints from the K20. Their punch history is kept here."
                          confirmLabel="Delete"
                          onConfirm={() => remove(user)}
                        />
                      </>
                    )}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </>
      )}
    </>
  )
}
