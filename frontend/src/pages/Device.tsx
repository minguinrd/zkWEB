import { useMutation, useQueryClient } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { toast } from 'sonner'
import { ConfirmDialog } from '@/components/ConfirmDialog'
import { PageHeader } from '@/components/PageHeader'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { send } from '@/lib/api'
import { t } from '@/lib/i18n'

function Action(props: { title: string; description: string; children: ReactNode }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{props.title}</CardTitle>
        <CardDescription>{props.description}</CardDescription>
      </CardHeader>
      <CardContent>{props.children}</CardContent>
    </Card>
  )
}

export function Device() {
  const queryClient = useQueryClient()
  const setClock = useMutation({
    mutationFn: () => send('POST', '/api/device/time'),
    onSuccess: () => toast.success(t('Clock updated on the K20')),
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['status'] }),
  })

  async function restart() {
    await send('POST', '/api/device/restart')
    toast.success(t('The K20 is restarting'))
  }

  async function clear() {
    const { cleared } = await send<{ cleared: number }>('POST', '/api/device/clear-punches', {
      confirm: 'CLEAR',
    })
    toast.success(t('{count} punches cleared from the K20', { count: cleared }))
    queryClient.invalidateQueries()
  }

  return (
    <>
      <PageHeader title={t('Device')} />
      <Action title={t('Clock')} description={t("Copies the server's date and time to the K20.")}>
        <Button variant="outline" disabled={setClock.isPending} onClick={() => setClock.mutate()}>
          {t('Set clock to server time')}
        </Button>
      </Action>
      <Action title={t('Restart')} description={t('The K20 is unavailable for about a minute.')}>
        <ConfirmDialog
          trigger={<Button variant="outline">{t('Restart')}</Button>}
          title={t('Restart the K20?')}
          description={t('Nobody can punch in or out until it finishes restarting.')}
          confirmLabel={t('Restart')}
          onConfirm={restart}
        />
      </Action>
      <Action
        title={t('Punches on the device')}
        description={t('Frees memory on the K20. Every punch is saved here first; if that fails, nothing is cleared.')}
      >
        <ConfirmDialog
          trigger={<Button variant="destructive">{t('Clear punches')}</Button>}
          title={t('Clear all punches from the K20?')}
          description={t('They are saved here first, but the K20 cannot get them back.')}
          confirmLabel={t('Clear punches')}
          requireText={t('CLEAR')}
          onConfirm={clear}
        />
      </Action>
    </>
  )
}
