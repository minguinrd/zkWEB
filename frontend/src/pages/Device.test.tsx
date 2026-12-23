import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Device } from './Device'

test('clearing needs the exact word CLEAR', async () => {
  const calls = mockApi({ 'POST /api/device/clear-punches': { cleared: 20 } })
  renderPage(<Device />)
  await userEvent.click(screen.getByRole('button', { name: 'Clear punches' }))
  const dialog = await screen.findByRole('alertdialog')
  const confirm = within(dialog).getByRole('button', { name: 'Clear punches' })
  const input = within(dialog).getByRole('textbox')
  await userEvent.type(input, 'clear')
  expect(confirm).toBeDisabled()
  await userEvent.clear(input)
  await userEvent.type(input, 'CLEAR')
  expect(confirm).toBeEnabled()
  await userEvent.click(confirm)
  expect(await screen.findByText('20 punches cleared from the K20')).toBeVisible()
  expect(calls[0].body).toEqual({ confirm: 'CLEAR' })
})
