import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Dashboard } from './Dashboard'

const offline = {
  online: false,
  device: null,
  error: 'The K20 did not respond correctly: timed out',
  stored_punches: 1234,
  last_success: '2026-12-23T08:05:00',
  last_error: null,
}

test('offline device still shows the error and stored history', async () => {
  mockApi({ 'GET /api/status': offline })
  renderPage(<Dashboard />)
  expect(await screen.findByText('Offline')).toBeVisible()
  expect(screen.getByText(/timed out/)).toBeVisible()
  expect(screen.getByText('1234')).toBeVisible()
  expect(screen.getByText('2026-12-23 08:05:00')).toBeVisible()
})

test('sync now reports how many punches are new', async () => {
  const calls = mockApi({ 'GET /api/status': offline, 'POST /api/sync': { new: 3 } })
  renderPage(<Dashboard />)
  await userEvent.click(await screen.findByRole('button', { name: 'Sync now' }))
  expect(await screen.findByText('3 new punches')).toBeVisible()
  expect(calls.some((c) => c.method === 'POST' && c.path === '/api/sync')).toBe(true)
})

test('a failed sync shows the reason', async () => {
  mockApi({
    'GET /api/status': offline,
    'POST /api/sync': Response.json({ detail: 'The K20 is busy' }, { status: 503 }),
  })
  renderPage(<Dashboard />)
  await userEvent.click(await screen.findByRole('button', { name: 'Sync now' }))
  expect(await screen.findByText('The K20 is busy')).toBeVisible()
})
