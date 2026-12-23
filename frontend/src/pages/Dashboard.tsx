import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { toast } from 'sonner'
import { LoadError } from '@/components/LoadError'
import { PageHeader } from '@/components/PageHeader'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Skeleton } from '@/components/ui/skeleton'
import { api, send, showTime, type Status } from '@/lib/api'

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

export function Dashboard() {
  const queryClient = useQueryClient()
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

  return (
    <>
      <PageHeader title="Dashboard">
        <Button disabled={sync.isPending} onClick={() => sync.mutate()}>
          {sync.isPending ? 'Syncing…' : 'Sync now'}
        </Button>
      </PageHeader>
      {status.isPending && <Skeleton className="h-48" />}
      {status.error && <LoadError error={status.error} onRetry={() => status.refetch()} />}
      {data && (
        <>
          <div>
            <Badge variant={data.online ? 'default' : 'destructive'}>
              {data.online ? 'Online' : 'Offline'}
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
          <div className="grid gap-4 md:grid-cols-2">
            <Facts
              title="History"
              facts={[
                ['Stored punches', data.stored_punches],
                ['Last sync', showTime(data.last_success)],
              ]}
            />
            {data.device && (
              <Facts
                title="Device"
                facts={[
                  ['Name', data.device.name],
                  ['Serial number', data.device.serial],
                  ['Firmware', data.device.firmware],
                  ['Clock', showTime(data.device.time)],
                  ['Users', data.device.users],
                  ['Punches on device', data.device.punches],
                  ['Fingerprints', data.device.fingers],
                ]}
              />
            )}
          </div>
        </>
      )}
    </>
  )
}
