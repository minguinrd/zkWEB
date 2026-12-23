import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { InstallButton } from '@/components/InstallButton'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { useCan } from '@/lib/useMe'
import { cn } from '@/lib/utils'
import { api, send, showTime, type Backup, type Status } from '@/lib/api'
import { t } from '@/lib/i18n'

function Facts({ title, facts }: { title: string; facts: [string, string | number][] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <dl className="grid grid-cols-2 gap-2 text-sm">
          {facts.map(([label, value]) => (
            <div key={label} className="contents">
              <dt className="text-muted-foreground">{label}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        </dl>
      </CardContent>
    </Card>
  )
}

function Backups() {
  const backups = useQuery({ queryKey: ['backups'], queryFn: () => api<Backup[]>('/api/backups') })
  return (
    <Card>
      <CardHeader>
        <CardTitle>{t('Backups')}</CardTitle>
        <CardDescription>
          {t("One a day, and the last 5 are kept on this server. Download one now and then to keep a copy elsewhere. They contain names, attendance and the app's accounts.")}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {backups.isPending && <Skeleton className="h-8" />}
        {backups.error && <LoadError error={backups.error} onRetry={() => backups.refetch()} />}
        {backups.data?.length === 0 && <p>{t('No backups yet.')}</p>}
        {backups.data?.map(({ date, size }) => (
          <div key={date} className="flex items-center gap-4">
            <span className="flex-1">{date}</span>
            <span className="text-muted-foreground">{(size / 1_000_000).toFixed(1)} MB</span>
            <a
              className={cn(buttonVariants({ variant: 'outline', size: 'sm' }))}
              href={`/api/backups/${date}.db`}
              download
              aria-label={t('Download backup from {date}', { date })}
            >
              {t('Download')}
            </a>
          </div>
        ))}
      </CardContent>
    </Card>
  )
}

const FULL_WARNING = 80

export function Dashboard() {
  const queryClient = useQueryClient()
  const canSync = useCan('operator')
  const isAdmin = useCan('admin')
  const status = useQuery({
    queryKey: ['status'],
    queryFn: () => api<Status>('/api/status'),
    refetchInterval: 30_000,
  })
  const sync = useMutation({
    mutationFn: () => send<{ new: number }>('POST', '/api/sync'),
    onSuccess: (result) =>
      toast.success(
        result.new === 1 ? t('1 new punch') : t('{count} new punches', { count: result.new }),
      ),
    onSettled: () => queryClient.invalidateQueries(),
  })
  const { data } = status
  const used = data?.device
    ? Math.round((100 * data.device.punches) / data.device.punch_capacity)
    : 0

  return (
    <>
      <PageHeader title={t('Dashboard')}>
        <div className="flex flex-wrap gap-2">
          <InstallButton />
          {canSync && (
            <Button disabled={sync.isPending} onClick={() => sync.mutate()}>
              {sync.isPending ? t('Syncing…') : t('Sync now')}
            </Button>
          )}
        </div>
      </PageHeader>
      {status.isPending && <Skeleton className="h-48" />}
      {status.error && <LoadError error={status.error} onRetry={() => status.refetch()} />}
      {data && (
        <>
          <div>
            <Badge variant={data.online ? 'default' : data.busy ? 'secondary' : 'destructive'}>
              {data.online ? t('Online') : data.busy ? t('Busy') : t('Offline')}
            </Badge>
          </div>
          {data.error && (
            <Alert variant="destructive">
              <AlertTitle>{t('The K20 is not available')}</AlertTitle>
              <AlertDescription>{data.error}</AlertDescription>
            </Alert>
          )}
          {data.last_error && data.last_error !== data.error && (
            <Alert variant="destructive">
              <AlertTitle>{t('The last sync failed')}</AlertTitle>
              <AlertDescription>{data.last_error}</AlertDescription>
            </Alert>
          )}
          {used >= FULL_WARNING && (
            <Alert variant="destructive">
              <AlertTitle>{t('The K20 is {used}% full', { used })}</AlertTitle>
              <AlertDescription>
                {t('Once it is full it may stop recording punches. Check that there is a recent backup, then clear the punches on the Device page.')}
              </AlertDescription>
            </Alert>
          )}
          {data.backup_overdue && (
            <Alert variant="destructive">
              <AlertTitle>{t('Backups are not running')}</AlertTitle>
              <AlertDescription>
                {t('Check that the backup folder exists and that the app can write to it.')}
              </AlertDescription>
            </Alert>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <Facts
              title={t('History')}
              facts={[
                [t('Stored punches'), data.stored_punches],
                [t('Last sync'), showTime(data.last_success)],
                [t('Last backup'), data.last_backup ?? t('Never')],
              ]}
            />
            {data.device && (
              <Facts
                title={t('Device')}
                facts={[
                  [t('Name'), data.device.name],
                  [t('Serial number'), data.device.serial],
                  [t('Firmware'), data.device.firmware],
                  [t('Clock'), data.device.time ? showTime(data.device.time) : t('Unknown')],
                  [t('Users'), data.device.users],
                  [
                    t('Punches on device'),
                    t('{count} of {capacity} ({used}%)', {
                      count: data.device.punches,
                      capacity: data.device.punch_capacity,
                      used,
                    }),
                  ],
                  [t('Fingerprints'), data.device.fingers],
                ]}
              />
            )}
          </div>
          {isAdmin && <Backups />}
        </>
      )}
    </>
  )
}
