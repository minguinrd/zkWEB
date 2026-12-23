import { useMutation, useQueryClient } from '@tanstack/react-query'
import { type FormEvent, type ReactElement, useState } from 'react'
import { toast } from 'sonner'
import { Button } from '@/components/ui/button'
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { type Account, MIN_PASSWORD, type Role, ROLES, send } from '@/lib/api'
import { t } from '@/lib/i18n'

function AccountForm({ account, onDone }: { account?: Account; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [username, setUsername] = useState(account?.username ?? '')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>(account?.role ?? 'viewer')

  const save = useMutation({
    mutationFn: () =>
      account
        ? send('PUT', `/api/accounts/${account.id}`, { role, password: password || null })
        : send('POST', '/api/accounts', { username, password, role }),
    onSuccess: () => {
      toast.success(t('Account {name} saved', { name: username }))
      onDone()
    },
    // Someone may have just changed their own role.
    onSettled: () => queryClient.invalidateQueries(),
    meta: { inlineError: true },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="account-username">{t('Username')}</Label>
        <Input
          id="account-username"
          autoComplete="off"
          required
          readOnly={!!account}
          pattern="[A-Za-z0-9._\-]{1,32}"
          title={t('Up to 32 letters, numbers, dots, hyphens or underscores')}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="account-password">{t('Password')}</Label>
        <Input
          id="account-password"
          type="password"
          autoComplete="new-password"
          required={!account}
          minLength={MIN_PASSWORD}
          aria-describedby="account-password-help"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />
        <p id="account-password-help" className="text-sm text-muted-foreground">
          {account && `${t('Leave blank to keep the current password.')} `}
          {t('At least {min} characters.', { min: MIN_PASSWORD })}
        </p>
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="account-role">{t('Role')}</Label>
        <Select items={ROLES} value={role} onValueChange={(value) => value && setRole(value)}>
          <SelectTrigger id="account-role" className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {Object.entries(ROLES).map(([value, label]) => (
              <SelectItem key={value} value={value}>
                {label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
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

/** Adds an account, or edits the given one. */
export function AccountDialog({ trigger, account }: { trigger: ReactElement; account?: Account }) {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={trigger} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{account ? t('Edit account') : t('Add account')}</DialogTitle>
        </DialogHeader>
        <AccountForm account={account} onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}
