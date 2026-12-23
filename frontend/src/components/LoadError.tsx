import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Button } from '@/components/ui/button'
import { t } from '@/lib/i18n'

export function LoadError({ error, onRetry }: { error: Error; onRetry: () => void }) {
  return (
    <Alert variant="destructive">
      <AlertTitle>{t('Could not load this page')}</AlertTitle>
      <AlertDescription className="flex flex-col items-start gap-2">
        {error.message}
        <Button variant="outline" size="sm" onClick={onRetry}>
          {t('Retry')}
        </Button>
      </AlertDescription>
    </Alert>
  )
}
