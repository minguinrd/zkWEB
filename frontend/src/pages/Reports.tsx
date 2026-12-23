import { PunchList } from '@/components/PunchList'
import type { DailyRow } from '@/lib/api'
import { t } from '@/lib/i18n'

export function Reports() {
  return (
    <PunchList<DailyRow>
      title={t('Daily report')}
      path="/api/daily"
      columns={[t('Date'), t('Person'), t('ID'), t('First'), t('Last'), t('Hours between'), t('All punches')]}
    >
      {(d) => [d.date, d.name, d.user_id, d.first, d.last, d.hours, d.times]}
    </PunchList>
  )
}
