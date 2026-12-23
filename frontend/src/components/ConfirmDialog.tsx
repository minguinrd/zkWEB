import { useMutation } from '@tanstack/react-query'
import { type ReactElement, useId, useState } from 'react'
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from '@/components/ui/alert-dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { t } from '@/lib/i18n'

type Props = {
  trigger: ReactElement
  title: string
  description: string
  confirmLabel: string
  onConfirm: () => Promise<unknown>
  requireText?: string
}

export function ConfirmDialog(props: Props) {
  const { trigger, title, description, confirmLabel, onConfirm, requireText } = props
  const id = useId()
  const [open, setOpen] = useState(false)
  const [typed, setTyped] = useState('')
  const confirm = useMutation({
    mutationFn: onConfirm,
    onSuccess: () => setOpen(false),
    meta: { inlineError: true },
  })

  function changeOpen(next: boolean) {
    setOpen(next)
    if (next) {
      setTyped('')
      confirm.reset()
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={changeOpen}>
      <AlertDialogTrigger render={trigger} />
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{title}</AlertDialogTitle>
          <AlertDialogDescription>{description}</AlertDialogDescription>
        </AlertDialogHeader>
        {requireText && (
          <div className="flex flex-col gap-2">
            <Label htmlFor={id}>{t('Type {text} to confirm', { text: requireText })}</Label>
            <Input
              id={id}
              autoComplete="off"
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
            />
          </div>
        )}
        {confirm.error && (
          <p role="alert" className="text-sm text-destructive">
            {confirm.error.message}
          </p>
        )}
        <AlertDialogFooter>
          <AlertDialogCancel>{t('Cancel')}</AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={confirm.isPending || (requireText !== undefined && typed !== requireText)}
            onClick={() => confirm.mutate()}
          >
            {confirmLabel}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
