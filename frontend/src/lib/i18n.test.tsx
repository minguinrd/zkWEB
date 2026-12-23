import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, test, vi } from 'vitest'
import { mockApi } from '@/test/render'

/** The language is fixed when the page loads, so load the app again. */
async function load(cookie: string, browser = 'en-US') {
  document.cookie = cookie
  vi.spyOn(navigator, 'language', 'get').mockReturnValue(browser)
  vi.resetModules()
  return (await import('../App')).default
}

const noCookie = 'lang=; max-age=0; path=/'
afterEach(() => {
  document.cookie = noCookie
  vi.restoreAllMocks()
})

test('follows the browser until someone chooses', async () => {
  await load(noCookie, 'es-DO')
  expect(document.documentElement.lang).toBe('es')
  expect(document.cookie).toContain('lang=es') // for the server and its exports
  await load('lang=en; path=/', 'es-DO')
  expect(document.documentElement.lang).toBe('en')
  await load(noCookie, 'fr-FR')
  expect(document.documentElement.lang).toBe('en')
})

test('shows the app in Spanish, with a switch to English', async () => {
  const App = await load('lang=es; path=/')
  window.history.pushState({}, '', '/device')
  const calls = mockApi({ 'POST /api/device/clear-punches': { cleared: 1 } })
  render(<App />)
  expect(await screen.findByRole('link', { name: 'Usuarios' })).toBeVisible()
  expect(screen.getByRole('button', { name: 'English' })).toBeVisible()

  await userEvent.click(screen.getByRole('button', { name: 'Borrar marcaciones' }))
  await userEvent.type(await screen.findByLabelText('Escriba BORRAR para confirmar'), 'BORRAR')
  await userEvent.click(screen.getByRole('button', { name: 'Borrar marcaciones' }))
  expect(await screen.findByText('1 marcaciones borradas del K20')).toBeVisible()
  expect(calls.find((c) => c.method === 'POST')?.body).toEqual({ confirm: 'CLEAR' })
})
