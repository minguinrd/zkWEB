import { PunchList } from '@/components/PunchList'
import { type Punch, showTime } from '@/lib/api'

export function Attendance() {
  return (
    <PunchList<Punch>
      title="Attendance"
      path="/api/punches"
      columns={['Time', 'Person', 'ID', 'State on device']}
    >
      {(p) => [showTime(p.timestamp), p.name, p.user_id, p.state]}
    </PunchList>
  )
}
