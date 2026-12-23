import { PunchList } from '@/components/PunchList'
import { type Punch, showTime } from '@/lib/api'
import { t } from '@/lib/i18n'

export function Attendance() {
  return (
    <PunchList<Punch>
      title={t('Attendance')}
      path="/api/punches"
      columns={[t('Time'), t('Person'), t('ID'), t('State on device')]}
    >
      {(p) => [showTime(p.timestamp), p.name, p.user_id, p.state]}
    </PunchList>
  )
}
