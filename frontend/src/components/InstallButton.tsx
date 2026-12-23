import { Button } from '@/components/ui/button'
import { t } from '@/lib/i18n'
import { useInstall } from '@/lib/install'

export function InstallButton() {
  const install = useInstall()
  if (!install) return null
  return (
    <Button variant="outline" onClick={install}>
      {t('Install app')}
    </Button>
  )
}
