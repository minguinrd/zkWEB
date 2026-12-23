import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, expect, test } from 'vitest'
import App from './App'
import { mockApi } from './test/render'

const status = {
  online: true,
  busy: false,
  device: null,
  error: null,
  stored_punches: 5,
  last_success: null,
  last_error: null,
  last_backup: '2026-12-23',
  backup_overdue: false,
}
const viewer = { 'GET /api/me': { username: 'vera', role: 'viewer' }, 'GET /api/status': status }

beforeEach(() => window.history.pushState({}, '', '/'))

test('a viewer sees no admin pages, sync button or backups', async () => {
  const calls = mockApi(viewer)
  render(<App />)
  expect(await screen.findByText('Stored punches')).toBeVisible()
  expect(screen.getByRole('link', { name: 'Reports' })).toBeVisible()
  for (const name of ['Users', 'Device', 'Accounts'])
    expect(screen.queryByRole('link', { name })).toBeNull()
  expect(screen.queryByRole('button', { name: 'Sync now' })).toBeNull()
  expect(calls.some((c) => c.path === '/api/backups')).toBe(false)
})

test('a viewer opening an admin address lands on the dashboard', async () => {
  window.history.pushState({}, '', '/device')
  mockApi(viewer)
  render(<App />)
  expect(await screen.findByRole('heading', { name: 'Dashboard' })).toBeVisible()
})

test('an administrator sees every page', async () => {
  mockApi({ 'GET /api/status': status, 'GET /api/backups': [] })
  render(<App />)
  expect(await screen.findByRole('link', { name: 'Accounts' })).toBeVisible()
  expect(await screen.findByRole('button', { name: 'Sync now' })).toBeVisible()
})

test('changes the own password', async () => {
  const calls = mockApi({ ...viewer, 'PUT /api/me/password': null })
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'vera' }))
  await userEvent.type(await screen.findByLabelText('Current password'), 'old')
  await userEvent.type(screen.getByLabelText('New password'), 'a brand new password')
  await userEvent.click(screen.getByRole('button', { name: 'Change password' }))
  await waitFor(() =>
    expect(calls.find((c) => c.method === 'PUT')?.body).toEqual({
      current: 'old',
      new: 'a brand new password',
    }),
  )
})
