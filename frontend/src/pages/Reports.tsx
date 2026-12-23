import { PunchList } from '@/components/PunchList'
import type { DailyRow } from '@/lib/api'
import { t } from '@/lib/i18n'

export function Reports() {
  return (
    <PunchList<DailyRow>
      title={t('Daily report')}
      path="/api/daily"
      columns={[t('Date'), t('Person'), t('First'), t('Last'), t('Hours between'), t('All punches')]}
    >
      {(d) => [d.date, d.name, d.first, d.last, d.hours, d.times]}
    </PunchList>
  )
}
