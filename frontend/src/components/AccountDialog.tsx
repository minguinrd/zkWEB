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
import { type Account, MIN_PASSWORD, send } from '@/lib/api'

function AccountForm({ account, onDone }: { account?: Account; onDone: () => void }) {
  const queryClient = useQueryClient()
  const [username, setUsername] = useState(account?.username ?? '')
  const [password, setPassword] = useState('')
  const [isAdmin, setIsAdmin] = useState(account?.role === 'admin')

  const save = useMutation({
    mutationFn: () => {
      const role = isAdmin ? 'admin' : 'viewer'
      return account
        ? send('PUT', `/api/accounts/${account.id}`, { role, password: password || null })
        : send('POST', '/api/accounts', { username, password, role })
    },
    onSuccess: () => {
      toast.success(`Account ${username} saved`)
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
        <Label htmlFor="account-username">Username</Label>
        <Input
          id="account-username"
          autoComplete="off"
          required
          readOnly={!!account}
          pattern="[A-Za-z0-9._\-]{1,32}"
          title="Up to 32 letters, numbers, dots, hyphens or underscores"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="account-password">Password</Label>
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
          {account && 'Leave blank to keep the current password. '}
          At least {MIN_PASSWORD} characters.
        </p>
      </div>
      <div className="flex items-center gap-2">
        <Checkbox id="account-admin" checked={isAdmin} onCheckedChange={setIsAdmin} />
        <Label htmlFor="account-admin">Administrator</Label>
      </div>
      {save.error && (
        <p role="alert" className="text-sm text-destructive">
          {save.error.message}
        </p>
      )}
      <DialogFooter>
        <Button type="submit" disabled={save.isPending}>
          Save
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
          <DialogTitle>{account ? 'Edit account' : 'Add account'}</DialogTitle>
        </DialogHeader>
        <AccountForm account={account} onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}
