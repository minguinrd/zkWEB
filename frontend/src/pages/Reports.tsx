import { PunchList } from '@/components/PunchList'
import type { DailyRow } from '@/lib/api'

export function Reports() {
  return (
    <PunchList<DailyRow>
      title="Daily report"
      path="/api/daily"
      columns={['Date', 'Person', 'ID', 'First', 'Last', 'Hours between', 'All punches']}
    >
      {(d) => [d.date, d.name, d.user_id, d.first, d.last, d.hours, d.times]}
    </PunchList>
  )
}
