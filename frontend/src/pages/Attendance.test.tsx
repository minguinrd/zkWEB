import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test } from 'vitest'
import { mockApi, renderPage } from '@/test/render'
import { Attendance } from './Attendance'

const punch = { user_id: '2', name: 'Luis Peña', timestamp: '2026-01-05T23:59:00', state: null }

test('filters from the URL reach the list and the export', async () => {
  const calls = mockApi({
    'GET /api/people': [{ user_id: '2', name: 'Luis Peña' }],
    'GET /api/punches': { items: [punch], total: 120 },
  })
  renderPage(<Attendance />, '/attendance?user_id=2&from=2026-01-05&to=2026-01-05&page=2')
  expect(await screen.findByText('2026-01-05 11:59:00 PM')).toBeVisible()
  expect(screen.getByText('Page 2 of 3')).toBeVisible()
  expect(calls.find((c) => c.path.startsWith('/api/punches?'))?.path).toBe(
    '/api/punches?user_id=2&from=2026-01-05&to=2026-01-05&page=2',
  )
  expect(screen.getByRole('link', { name: 'Export CSV' })).toHaveAttribute(
    'href',
    '/api/punches.csv?user_id=2&from=2026-01-05&to=2026-01-05',
  )
})

test('changing a filter goes back to page 1', async () => {
  const calls = mockApi({
    'GET /api/people': [],
    'GET /api/punches': { items: [punch], total: 120 },
  })
  renderPage(<Attendance />, '/attendance?from=2026-01-05&page=2')
  await userEvent.click(await screen.findByRole('button', { name: 'Clear filters' }))
  await waitFor(() => expect(calls.some((c) => c.path === '/api/punches?')).toBe(true))
})

test('a punch without a state shows a dash', async () => {
  mockApi({
    'GET /api/people': [],
    'GET /api/punches': { items: [punch, { ...punch, user_id: '3', state: 'Check-out' }], total: 2 },
  })
  renderPage(<Attendance />)
  expect(await screen.findByRole('cell', { name: '—' })).toBeVisible()
  expect(screen.getByRole('cell', { name: 'Check-out' })).toBeVisible()
})
