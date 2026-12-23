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
  busy: false,
  last_backup: '2026-12-23',
  backup_overdue: false,
}

const device = {
  name: 'K20',
  serial: 'X',
  firmware: 'Ver',
  time: '2026-12-23T08:05:00',
  users: 3,
  punches: 43000,
  punch_capacity: 50000,
  fingers: 3,
}

test('offline device still shows the error and stored history', async () => {
  mockApi({ 'GET /api/backups': [], 'GET /api/status': offline })
  renderPage(<Dashboard />)
  expect(await screen.findByText('Offline')).toBeVisible()
  expect(screen.getByText(/timed out/)).toBeVisible()
  expect(screen.getByText('1234')).toBeVisible()
  expect(screen.getByText('2026-12-23 8:05:00 AM')).toBeVisible()
})

test('sync now reports how many punches are new', async () => {
  const calls = mockApi({ 'GET /api/backups': [], 'GET /api/status': offline, 'POST /api/sync': { new: 3 } })
  renderPage(<Dashboard />)
  await userEvent.click(await screen.findByRole('button', { name: 'Sync now' }))
  expect(await screen.findByText('3 new punches')).toBeVisible()
  expect(calls.some((c) => c.method === 'POST' && c.path === '/api/sync')).toBe(true)
})

test('a failed sync shows the reason', async () => {
  mockApi({
    'GET /api/backups': [],
    'GET /api/status': offline,
    'POST /api/sync': Response.json({ detail: 'The K20 is busy' }, { status: 503 }),
  })
  renderPage(<Dashboard />)
  await userEvent.click(await screen.findByRole('button', { name: 'Sync now' }))
  expect(await screen.findByText('The K20 is busy')).toBeVisible()
})

test('warns when the device is nearly full', async () => {
  mockApi({ 'GET /api/backups': [], 'GET /api/status': { ...offline, online: true, error: null, device } })
  renderPage(<Dashboard />)
  expect(await screen.findByText('The K20 is 86% full')).toBeVisible()
})

test('no warning while there is room', async () => {
  const roomy = { ...device, punches: 100 }
  mockApi({ 'GET /api/backups': [], 'GET /api/status': { ...offline, online: true, error: null, device: roomy } })
  renderPage(<Dashboard />)
  expect(await screen.findByText('100 of 50000 (0%)')).toBeVisible()
  expect(screen.queryByText(/% full/)).toBeNull()
})

test('warns when backups stop', async () => {
  mockApi({ 'GET /api/backups': [], 'GET /api/status': { ...offline, last_backup: null, backup_overdue: true } })
  renderPage(<Dashboard />)
  expect(await screen.findByText('Backups are not running')).toBeVisible()
})

test('a busy device is not shown as offline', async () => {
  mockApi({ 'GET /api/backups': [], 'GET /api/status': { ...offline, busy: true } })
  renderPage(<Dashboard />)
  expect(await screen.findByText('Busy')).toBeVisible()
  expect(screen.queryByText('Offline')).toBeNull()
})

test('lists backups to download', async () => {
  mockApi({
    'GET /api/status': offline,
    'GET /api/backups': [{ date: '2026-12-23', size: 4_096_000 }],
  })
  renderPage(<Dashboard />)
  const link = await screen.findByRole('link', { name: 'Download backup from 2026-12-23' })
  expect(link).toHaveAttribute('href', '/api/backups/2026-12-23.db')
  expect(screen.getByText('4.1 MB')).toBeVisible()
})
