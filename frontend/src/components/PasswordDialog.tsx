import { useMutation } from '@tanstack/react-query'
import { type FormEvent, useState } from 'react'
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
import { MIN_PASSWORD, send } from '@/lib/api'
import { t } from '@/lib/i18n'

function PasswordForm({ onDone }: { onDone: () => void }) {
  const [current, setCurrent] = useState('')
  const [next, setNext] = useState('')
  const save = useMutation({
    mutationFn: () => send('PUT', '/api/me/password', { current, new: next }),
    onSuccess: () => {
      toast.success(t('Password changed'))
      onDone()
    },
    meta: { inlineError: true },
  })

  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }

  return (
    <form onSubmit={submit} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <Label htmlFor="current-password">{t('Current password')}</Label>
        <Input
          id="current-password"
          type="password"
          autoComplete="current-password"
          required
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
        />
      </div>
      <div className="flex flex-col gap-2">
        <Label htmlFor="new-password">{t('New password')}</Label>
        <Input
          id="new-password"
          type="password"
          autoComplete="new-password"
          required
          minLength={MIN_PASSWORD}
          aria-describedby="new-password-help"
          value={next}
          onChange={(e) => setNext(e.target.value)}
        />
        <p id="new-password-help" className="text-sm text-muted-foreground">
          {t('At least {min} characters. Your other devices will be logged out.', {
            min: MIN_PASSWORD,
          })}
        </p>
      </div>
      {save.error && (
        <p role="alert" className="text-sm text-destructive">
          {save.error.message}
        </p>
      )}
      <DialogFooter>
        <Button type="submit" disabled={save.isPending}>
          {t('Change password')}
        </Button>
      </DialogFooter>
    </form>
  )
}

/** The account's name in the header; opens the password form. */
export function PasswordDialog({ username }: { username: string }) {
  const [open, setOpen] = useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="ghost">{username}</Button>} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{t('Change password for {name}', { name: username })}</DialogTitle>
        </DialogHeader>
        <PasswordForm onDone={() => setOpen(false)} />
      </DialogContent>
    </Dialog>
  )
}
