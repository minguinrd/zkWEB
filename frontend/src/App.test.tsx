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
  for (const name of ['Users', 'Device', 'Accounts', 'Activity'])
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
  expect(screen.getByRole('link', { name: 'Activity' })).toBeVisible()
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

test('an operator gets users and sync, but only for ordinary K20 users', async () => {
  const person = { card: 0, has_pin: false, fingers: [], is_admin: false, other_role: false }
  const calls = mockApi({
    'GET /api/me': { username: 'olga', role: 'operator' },
    'GET /api/status': status,
    'GET /api/users': [
      { ...person, user_id: '1', name: 'Ana', is_admin: true },
      { ...person, user_id: '2', name: 'Luis' },
      { ...person, user_id: '3', name: 'Marta', other_role: true },
    ],
  })
  render(<App />)
  expect(await screen.findByRole('button', { name: 'Sync now' })).toBeVisible()
  expect(calls.some((c) => c.path === '/api/backups')).toBe(false)
  for (const name of ['Device', 'Accounts', 'Activity'])
    expect(screen.queryByRole('link', { name })).toBeNull()

  await userEvent.click(screen.getByRole('link', { name: 'Users' }))
  await userEvent.click(await screen.findByRole('button', { name: 'Edit Luis' }))
  expect(await screen.findByLabelText('Name')).toBeVisible()
  expect(screen.queryByRole('checkbox', { name: 'Device administrator' })).toBeNull()
  for (const name of ['Edit Ana', 'Delete Ana', 'Edit Marta', 'Delete Marta'])
    expect(screen.queryByRole('button', { name, hidden: true })).toBeNull()
})

test('the phone menu opens, and closes after choosing a page', async () => {
  mockApi({ ...viewer, 'GET /api/people': [], 'GET /api/daily': { items: [], total: 0 } })
  render(<App />)
  const menu = await screen.findByRole('button', { name: 'Menu' })
  expect(menu).toHaveAttribute('aria-expanded', 'false')
  await userEvent.click(menu)
  expect(menu).toHaveAttribute('aria-expanded', 'true')
  await userEvent.click(await screen.findByRole('link', { name: 'Reports' }))
  expect(await screen.findByRole('heading', { name: 'Daily report' })).toBeVisible()
  expect(menu).toHaveAttribute('aria-expanded', 'false')
})
