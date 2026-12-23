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
import { t } from '@/lib/i18n'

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
    toast.success(t('{name} deleted from the K20', { name: user.name }))
    queryClient.invalidateQueries({ queryKey: ['users'] })
  }

  return (
    <>
      <PageHeader title={t('Users')}>
        <UserDialog trigger={<Button>{t('Add user')}</Button>} />
      </PageHeader>
      {users.isPending && <Skeleton className="h-48" />}
      {users.error && <LoadError error={users.error} onRetry={() => users.refetch()} />}
      {users.data && !users.error && (
        <>
          <Input
            type="search"
            aria-label={t('Search users')}
            placeholder={t('Search by name or ID')}
            className="max-w-sm"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>{t('ID')}</TableHead>
                <TableHead>{t('Name')}</TableHead>
                <TableHead>{t('Card')}</TableHead>
                <TableHead>{t('Role')}</TableHead>
                <TableHead>{t('PIN')}</TableHead>
                <TableHead>{t('Fingerprints')}</TableHead>
                <TableHead>
                  <span className="sr-only">{t('Actions')}</span>
                </TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {shown.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>{users.data.length ? t('No users match.') : t('No users on the K20 yet.')}</TableCell>
                </TableRow>
              )}
              {shown.map((user) => (
                <TableRow key={user.user_id}>
                  <TableCell label={t('ID')}>{user.user_id}</TableCell>
                  <TableCell label={t('Name')}>{user.name}</TableCell>
                  <TableCell label={t('Card')}>{user.card || '—'}</TableCell>
                  <TableCell label={t('Role')}>{user.is_admin ? t('Administrator') : user.other_role ? t('Special') : t('User')}</TableCell>
                  <TableCell label={t('PIN')}>{user.has_pin ? t('Set') : t('Not set')}</TableCell>
                  <TableCell label={t('Fingerprints')}>{user.fingers.length ? t('No. {list}', { list: user.fingers.join(', ') }) : t('None')}</TableCell>
                  <TableCell className="flex justify-end gap-2">
                    {(isAdmin || !(user.is_admin || user.other_role)) && (
                      <>
                        <UserDialog
                          user={user}
                          trigger={
                            <Button variant="outline" size="sm" aria-label={t('Edit {name}', { name: user.name })}>
                              {t('Edit')}
                            </Button>
                          }
                        />
                        <ConfirmDialog
                          trigger={
                            <Button variant="destructive" size="sm" aria-label={t('Delete {name}', { name: user.name })}>
                              {t('Delete')}
                            </Button>
                          }
                          title={t('Delete {name}?', { name: user.name })}
                          description={t('This removes the person and their fingerprints from the K20. Their punch history is kept here.')}
                          confirmLabel={t('Delete')}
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
