import { Button } from '@/components/ui/button'
import { changeLang, lang } from '@/lib/i18n'

/** Offers the other language, named in that language. */
export function LanguageSwitch() {
  const other = lang === 'es' ? 'en' : 'es'
  return (
    <Button variant="ghost" lang={other} onClick={() => changeLang(other)}>
      {other === 'es' ? 'Español' : 'English'}
    </Button>
  )
}
