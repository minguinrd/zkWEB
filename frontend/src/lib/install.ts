import { useSyncExternalStore } from 'react'

/** Chromium's offer to install the app. Safari and Firefox never send one. */
type InstallOffer = Event & { prompt: () => Promise<unknown> }

let offer: InstallOffer | null = null
const listeners = new Set<() => void>()

function setOffer(next: InstallOffer | null) {
  offer = next
  for (const listener of listeners) listener()
}

// Outside React, because the offer can come before anything is on screen.
window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault()
  setOffer(event as InstallOffer)
})
window.addEventListener('appinstalled', () => setOffer(null))

function subscribe(listener: () => void) {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

/** Opens the browser's install dialog, or null while it cannot be installed. */
export function useInstall() {
  const current = useSyncExternalStore(subscribe, () => offer)
  if (!current) return null
  return () => {
    setOffer(null) // each offer works only once
    return current.prompt()
  }
}
