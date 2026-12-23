import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Activity } from './Activity'

const entry = {
  at: '2026-12-23T13:20:05',
  username: 'olga',
  action: 'Deleted K20 user',
  detail: 'Eva (50)',
}

test('shows who did what and when, and turns pages', async () => {
  const calls = mockApi({
    'GET /api/activity': { items: [entry, { ...entry, username: 'vera', detail: '' }], total: 51 },
  })
  renderPage(<Activity />)
  const row = await screen.findByRole('row', { name: /olga/ })
  expect(row).toHaveTextContent('2026-12-23 1:20:05 PMolgaDeleted K20 userEva (50)')
  expect(screen.getByRole('row', { name: /vera/ })).toHaveTextContent('—')
  expect(screen.getByText('Page 1 of 2')).toBeVisible()
  await userEvent.click(screen.getByRole('button', { name: 'Next' }))
  await waitFor(() => expect(calls.at(-1)?.path).toBe('/api/activity?page=2'))
})

test('says when nothing has been recorded', async () => {
  mockApi({ 'GET /api/activity': { items: [], total: 0 } })
  renderPage(<Activity />)
  expect(await screen.findByText('Nothing recorded yet.')).toBeVisible()
})
