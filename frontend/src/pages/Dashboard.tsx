import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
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
        <CardTitle>Backups</CardTitle>
        <CardDescription>
          One a day, and the last 5 are kept on this server. Download one now and then to keep a copy
          elsewhere. They contain names, attendance and the app's
          accounts.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        {backups.isPending && <Skeleton className="h-8" />}
        {backups.error && <LoadError error={backups.error} onRetry={() => backups.refetch()} />}
        {backups.data?.length === 0 && <p>No backups yet.</p>}
        {backups.data?.map(({ date, size }) => (
          <div key={date} className="flex items-center gap-4">
            <span className="flex-1">{date}</span>
            <span className="text-muted-foreground">{(size / 1_000_000).toFixed(1)} MB</span>
            <a
              className={cn(buttonVariants({ variant: 'outline', size: 'sm' }))}
              href={`/api/backups/${date}.db`}
              download
              aria-label={`Download backup from ${date}`}
            >
              Download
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
      toast.success(`${result.new} new ${result.new === 1 ? 'punch' : 'punches'}`),
    onSettled: () => queryClient.invalidateQueries(),
  })
  const { data } = status
  const used = data?.device
    ? Math.round((100 * data.device.punches) / data.device.punch_capacity)
    : 0

  return (
    <>
      <PageHeader title="Dashboard">
        {canSync && (
          <Button disabled={sync.isPending} onClick={() => sync.mutate()}>
            {sync.isPending ? 'Syncing…' : 'Sync now'}
          </Button>
        )}
      </PageHeader>
      {status.isPending && <Skeleton className="h-48" />}
      {status.error && <LoadError error={status.error} onRetry={() => status.refetch()} />}
      {data && (
        <>
          <div>
            <Badge variant={data.online ? 'default' : data.busy ? 'secondary' : 'destructive'}>
              {data.online ? 'Online' : data.busy ? 'Busy' : 'Offline'}
            </Badge>
          </div>
          {data.error && (
            <Alert variant="destructive">
              <AlertTitle>The K20 is not available</AlertTitle>
              <AlertDescription>{data.error}</AlertDescription>
            </Alert>
          )}
          {data.last_error && data.last_error !== data.error && (
            <Alert variant="destructive">
              <AlertTitle>The last sync failed</AlertTitle>
              <AlertDescription>{data.last_error}</AlertDescription>
            </Alert>
          )}
          {used >= FULL_WARNING && (
            <Alert variant="destructive">
              <AlertTitle>The K20 is {used}% full</AlertTitle>
              <AlertDescription>
                Once it is full it may stop recording punches. Check that there is a recent backup,
                then clear the punches on the Device page.
              </AlertDescription>
            </Alert>
          )}
          {data.backup_overdue && (
            <Alert variant="destructive">
              <AlertTitle>Backups are not running</AlertTitle>
              <AlertDescription>
                Check that the backup folder exists and that the app can write to it.
              </AlertDescription>
            </Alert>
          )}
          <div className="grid gap-4 md:grid-cols-2">
            <Facts
              title="History"
              facts={[
                ['Stored punches', data.stored_punches],
                ['Last sync', showTime(data.last_success)],
                ['Last backup', data.last_backup ?? 'Never'],
              ]}
            />
            {data.device && (
              <Facts
                title="Device"
                facts={[
                  ['Name', data.device.name],
                  ['Serial number', data.device.serial],
                  ['Firmware', data.device.firmware],
                  ['Clock', data.device.time ? showTime(data.device.time) : 'Unknown'],
                  ['Users', data.device.users],
                  [
                    'Punches on device',
                    `${data.device.punches} of ${data.device.punch_capacity} (${used}%)`,
                  ],
                  ['Fingerprints', data.device.fingers],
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
