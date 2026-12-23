import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, type ReactElement, useState } from 'react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
import { Checkbox } from '@/components/ui/checkbox'
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { type DeviceUser, send } from '@/lib/api'
import { useCan } from '@/lib/useMe'
import { t } from '@/lib/i18n'

function UserForm({ user, onDone }: { user?: DeviceUser; onDone: () => void }) {
  const queryClient = useQueryClient()
  const canMakeAdmin = useCan('admin')
  const [userId, setUserId] = useState(user?.user_id ?? '')
  const [name, setName] = useState(user?.name ?? '')
  const [card, setCard] = useState(user?.card ? String(user.card) : '')
  const [pin, setPin] = useState('')
  const [removePin, setRemovePin] = useState(false)
  const [isAdmin, setIsAdmin] = useState(user?.is_admin ?? false)

  const save = useMutation({
    mutationFn: () => {
      const body = { name, card: Number(card), pin: removePin ? '' : pin || null, is_admin: isAdmin }
      return user
        ? send('PUT', `/api/users/${encodeURIComponent(user.user_id)}`, body)
        : send('POST', '/api/users', { ...body, user_id: userId })
    },
    onSuccess: () => {
      toast.success(t('{name} saved on the K20', { name }))
      onDone()
    },
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['users'] }),
    meta: { inlineError: true },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="user-id">{t('ID')}</Label>
        <Input
          id="user-id"
          inputMode="numeric"
          required
          readOnly={!!user}
          pattern={user ? undefined : '[1-9][0-9]{0,8}'}
          title={t('A number of up to 9 digits that does not start with 0')}
          value={userId}
          onChange={(e) => setUserId(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="user-name">{t('Name')}</Label>
        <Input
          id="user-name"
          required
          maxLength={24}
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="user-card">{t('Card number')}</Label>
        <Input
          id="user-card"
          inputMode="numeric"
          pattern="[0-9]{0,10}"
          title={t('Digits only')}
          value={card}
          onChange={(e) => setCard(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="user-pin">{t('PIN')}</Label>
        <Input
          id="user-pin"
          type="password"
          inputMode="numeric"
          autoComplete="new-password"
          pattern="[0-9]{0,8}"
          title={t('Up to 8 digits')}
          disabled={removePin}
          aria-describedby={user ? 'user-pin-help' : undefined}
          value={pin}
          onChange={(e) => setPin(e.target.value)}
        />
        {user && (
          <p id="user-pin-help" className="text-sm text-muted-foreground">
            {t('Leave blank to keep the current PIN')}
          </p>
        )}
      </div>
      {user?.has_pin && (
        <div className="flex items-center gap-2">
          <Checkbox id="user-remove-pin" checked={removePin} onCheckedChange={setRemovePin} />
          <Label htmlFor="user-remove-pin">{t('Remove PIN')}</Label>
        </div>
      )}
      {canMakeAdmin && (
        <div className="flex items-center gap-2">
          <Checkbox id="user-admin" checked={isAdmin} onCheckedChange={setIsAdmin} />
          <Label htmlFor="user-admin">{t('Device administrator')}</Label>
        </div>
      )}
      {user?.other_role && (
        <p className="text-sm text-muted-foreground">
          {t('This person has a special role on the K20. Saving replaces it with user or administrator.')}
        </p>
      )}
      {save.error && (
        <p role="alert" className="text-sm text-destructive">
          {save.error.message}
        </p>
      )}
      <DialogFooter>
        <Button type="submit" disabled={save.isPending}>
          {t('Save')}
        </Button>
      </DialogFooter>
    </form>
  )
}

/** Adds a user, or edits the given one. */
export function UserDialog({ trigger, user }: { trigger: ReactElement; user?: DeviceUser }) {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={trigger} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{user ? t('Edit user') : t('Add user')}</DialogTitle>
        </DialogHeader>
        <UserForm user={user} onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}
