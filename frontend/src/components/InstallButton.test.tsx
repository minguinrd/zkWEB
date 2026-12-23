import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'
import { InstallButton } from './InstallButton'

test('appears only while the browser offers to install, and asks it to', async () => {
  render(<InstallButton />)
  expect(screen.queryByRole('button')).toBeNull()

  const prompt = vi.fn().mockResolvedValue({ outcome: 'accepted' })
  const offer = Object.assign(new Event('beforeinstallprompt', { cancelable: true }), { prompt })
  act(() => void window.dispatchEvent(offer))
  expect(offer.defaultPrevented).toBe(true) // our button replaces the browser's banner

  await userEvent.click(screen.getByRole('button', { name: 'Install app' }))
  expect(prompt).toHaveBeenCalledOnce()
  expect(screen.queryByRole('button')).toBeNull() // an offer works only once
})

test('disappears when installed from the browser menu', () => {
  render(<InstallButton />)
  act(() => void window.dispatchEvent(new Event('beforeinstallprompt', { cancelable: true })))
  expect(screen.getByRole('button')).toBeVisible()
  act(() => void window.dispatchEvent(new Event('appinstalled')))
  expect(screen.queryByRole('button')).toBeNull()
})
